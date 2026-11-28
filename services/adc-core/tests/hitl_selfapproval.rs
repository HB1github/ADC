use adc_core::audit::sign::{Ed25519Signer, Ed25519Verifier};
use adc_core::audit::verify::verify_chain;
use adc_core::audit::AuditLog;
use adc_core::hitl::request::{file_request, request_hash, NewRequest};
use adc_core::hitl::token::ApprovalToken;
use adc_core::hitl::{authorize, ApprovalPolicy, ApprovalRequest, HitlError, MAX_TTL_SECS};
use ed25519_dalek::{SigningKey, VerifyingKey};
use std::path::PathBuf;
use std::process::{Command, Stdio};

const NOW: u64 = 1_800_000_000;

fn new_request<'a>(id: &'a str, author: &'a str) -> NewRequest<'a> {
    NewRequest {
        id,
        author,
        action: "deploy",
        class: "Internal",
        tier: "T0",
        policy: "p1",
        risk: "low",
        context_sha256: "",
    }
}

/// Hash der Standard-Anfrage HAK-1 des Autors `agent:dev`.
fn hash() -> String {
    request_hash(&new_request("HAK-1", "agent:dev"))
}

fn key() -> SigningKey {
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    SigningKey::from_bytes(&seed)
}

struct Fx {
    _d: tempfile::TempDir,
    db: PathBuf,
    log: AuditLog,
    audit: Ed25519Signer,
    audit_pk: VerifyingKey,
    hakan: SigningKey,
    hakan_pk: VerifyingKey,
}

fn fx() -> Fx {
    let d = tempfile::tempdir().unwrap();
    let db = d.path().join("audit.db");
    let (a, h) = (key(), key());
    Fx {
        log: AuditLog::open(&db).unwrap(),
        db,
        audit_pk: a.verifying_key(),
        audit: Ed25519Signer::new(a),
        hakan_pk: h.verifying_key(),
        hakan: h,
        _d: d,
    }
}

impl Fx {
    fn token(
        &self,
        issue: &str,
        hash: &str,
        approver: &str,
        nonce: &str,
        exp: u64,
    ) -> ApprovalToken {
        ApprovalToken::sign(
            &Ed25519Signer::new(self.hakan.clone()),
            issue,
            hash,
            approver,
            nonce,
            exp,
        )
    }
    fn file(&self, id: &str, author: &str) -> String {
        file_request(&self.log, &self.audit, &new_request(id, author)).unwrap()
    }

    fn approve(&self, id: &str, hash: &str, t: &ApprovalToken) -> Result<(), HitlError> {
        self.approve_with(id, hash, t, &self.hakan_pk, "hakan")
    }

    fn approve_with(
        &self,
        id: &str,
        hash: &str,
        t: &ApprovalToken,
        approver_key: &VerifyingKey,
        approver_id: &str,
    ) -> Result<(), HitlError> {
        let agents = [self.audit_pk];
        let policy = ApprovalPolicy {
            approver_id,
            approver_key,
            agent_keys: &agents,
        };
        let req = ApprovalRequest {
            issue_id: id,
            diff_hash: hash,
        };
        authorize(&self.log, &self.audit, &policy, &req, t, NOW)
    }

    /// Legt (falls noetig) die Anfrage HAK-1 an und gibt mit `t` frei.
    fn run(&self, t: &ApprovalToken) -> Result<(), HitlError> {
        self.approve("HAK-1", &hash(), t)
    }

    fn ok_token(&self, nonce: &str) -> ApprovalToken {
        self.token("HAK-1", &hash(), "hakan", nonce, NOW + 600)
    }

    fn entries(&self) -> Vec<(String, serde_json::Value)> {
        let c = rusqlite::Connection::open(&self.db).unwrap();
        let mut s = c
            .prepare("SELECT event_type, payload FROM audit ORDER BY seq")
            .unwrap();
        s.query_map([], |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)))
            .unwrap()
            .map(|r| r.unwrap())
            .map(|(e, p)| (e, serde_json::from_str(&p).unwrap()))
            .collect()
    }

    fn raw(&self, event: &str, payload: serde_json::Value) {
        self.log
            .append(&self.audit, event, "x", &payload.to_string())
            .unwrap();
    }
}

fn reason(r: Result<(), HitlError>) -> &'static str {
    match r {
        Err(HitlError::Rejected(s)) => s,
        Ok(()) => "approved",
        Err(HitlError::Db(e)) => panic!("{e}"),
    }
}

#[test]
fn valid_token_approves_and_records_a_checkable_proof() {
    let f = fx();
    assert_eq!(f.file("HAK-1", "agent:dev"), hash());
    assert_eq!(reason(f.run(&f.ok_token("n1"))), "approved");
    let v = Ed25519Verifier::new(f.audit_pk);
    assert_eq!(verify_chain(&f.db, &v).unwrap(), 2);
    let (event, p) = f.entries().pop().unwrap();
    assert_eq!(event, "hitl_approved");
    assert_eq!(
        (p["v"].as_u64(), p["method"].as_str()),
        (Some(2), Some("token"))
    );
    assert_eq!(p["author"], "agent:dev");
    let recorded = ApprovalToken::from_json(&p["proof"].to_string()).unwrap();
    assert!(recorded.signature_valid(&Ed25519Verifier::new(f.hakan_pk)));
    assert_eq!(recorded.diff_hash, hash());
}

#[test]
fn every_request_field_is_covered_by_the_hash() {
    let base = new_request("HAK-1", "agent:dev");
    let changed = [
        NewRequest {
            id: "HAK-2",
            ..base
        },
        NewRequest {
            author: "agent:qm",
            ..base
        },
        NewRequest {
            action: "delete",
            ..base
        },
        NewRequest {
            class: "Public",
            ..base
        },
        NewRequest { tier: "T1", ..base },
        NewRequest {
            policy: "p2",
            ..base
        },
        NewRequest {
            risk: "high",
            ..base
        },
        NewRequest {
            context_sha256: "ab",
            ..base
        },
    ];
    for c in changed {
        assert_ne!(request_hash(&c), request_hash(&base));
    }
}

#[test]
fn approval_needs_a_request_in_the_chain() {
    let f = fx();
    assert_eq!(reason(f.run(&f.ok_token("n1"))), "unknown_request");
}

#[test]
fn request_whose_fields_do_not_match_its_hash_is_rejected() {
    let f = fx();
    f.raw(
        "hitl_request",
        serde_json::json!({"v": 2, "issue_id": "HAK-1", "diff_hash": hash(), "author": "agent:dev",
            "action": "etwas anderes", "class": "Internal", "tier": "T0", "policy": "p1", "risk": "low",
            "context_sha256": null}),
    );
    assert_eq!(reason(f.run(&f.ok_token("n1"))), "request_hash_mismatch");
}

#[test]
fn old_request_format_is_rejected() {
    let f = fx();
    f.raw(
        "hitl_request",
        serde_json::json!({"issue_id": "HAK-1", "diff_hash": hash(), "author": "agent:dev"}),
    );
    assert_eq!(
        reason(f.run(&f.ok_token("n1"))),
        "unsupported_request_version"
    );
}

#[test]
fn denied_request_cannot_be_approved_afterwards() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    f.raw(
        "hitl_denied",
        serde_json::json!({"issue_id": "HAK-1", "diff_hash": hash()}),
    );
    assert_eq!(reason(f.run(&f.ok_token("n1"))), "already_decided");
}

#[test]
fn one_open_request_per_id_and_reopening_after_a_decision() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    let again = file_request(&f.log, &f.audit, &new_request("HAK-1", "agent:qm"));
    assert!(matches!(
        again,
        Err(HitlError::Rejected("request_already_open"))
    ));
    assert_eq!(f.entries().len(), 1);
    assert_eq!(reason(f.run(&f.ok_token("n1"))), "approved");
    f.file("HAK-1", "agent:dev");
    assert_eq!(reason(f.run(&f.ok_token("n2"))), "approved");
}

#[test]
fn token_json_roundtrip() {
    let f = fx();
    let t = f.ok_token("n1");
    assert_eq!(ApprovalToken::from_json(&t.to_json()), Some(t));
}

#[test]
fn agent_cannot_self_approve_with_own_key() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    let t = ApprovalToken::sign(&f.audit, "HAK-1", &hash(), "hakan", "n1", NOW + 600);
    let r = f.approve_with("HAK-1", &hash(), &t, &f.audit_pk, "hakan");
    assert_eq!(reason(r), "approver_key_is_agent_key");
}

#[test]
fn agent_signed_token_fails_against_hakan_key() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    let t = ApprovalToken::sign(&f.audit, "HAK-1", &hash(), "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run(&t)), "invalid_signature");
}

#[test]
fn author_from_the_chain_equal_to_approver_is_rejected() {
    let f = fx();
    let h = f.file("HAK-1", "hakan");
    let t = f.token("HAK-1", &h, "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.approve("HAK-1", &h, &t)), "self_approval");
}

#[test]
fn agent_identity_as_approver_is_rejected() {
    let f = fx();
    let h = f.file("HAK-1", "agent:qm");
    let t = f.token("HAK-1", &h, "agent:dev", "n1", NOW + 600);
    let r = f.approve_with("HAK-1", &h, &t, &f.hakan_pk, "agent:dev");
    assert_eq!(reason(r), "self_approval");
}

#[test]
fn replay_is_rejected_also_for_a_reopened_request() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    let t = f.ok_token("n1");
    assert_eq!(reason(f.run(&t)), "approved");
    assert_eq!(reason(f.run(&t)), "replay");
    f.file("HAK-1", "agent:dev");
    assert_eq!(reason(f.run(&t)), "replay");
}

#[test]
fn nonce_is_remembered_by_the_chain_not_by_a_deletable_table() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    assert_eq!(reason(f.run(&f.ok_token("n1"))), "approved");
    let c = rusqlite::Connection::open(&f.db).unwrap();
    let tables: i64 = c
        .query_row(
            "SELECT COUNT(*) FROM sqlite_master WHERE name = 'hitl_nonce'",
            [],
            |r| r.get(0),
        )
        .unwrap();
    assert_eq!(tables, 0);
}

#[test]
fn parallel_approvals_of_one_request_succeed_exactly_once() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    let seed = f.hakan.clone();
    let (db, audit_key, audit_pk, hakan_pk) = (f.db.clone(), key(), f.audit_pk, f.hakan_pk);
    let results: Vec<&'static str> = std::thread::scope(|s| {
        let handles: Vec<_> = (0..8)
            .map(|i| {
                let (db, seed, audit_key) = (db.clone(), seed.clone(), audit_key.clone());
                s.spawn(move || {
                    let log = AuditLog::open(&db).unwrap();
                    let t = ApprovalToken::sign(
                        &Ed25519Signer::new(seed),
                        "HAK-1",
                        &hash(),
                        "hakan",
                        &format!("p{i}"),
                        NOW + 600,
                    );
                    let agents = [audit_pk];
                    let policy = ApprovalPolicy {
                        approver_id: "hakan",
                        approver_key: &hakan_pk,
                        agent_keys: &agents,
                    };
                    let req = ApprovalRequest {
                        issue_id: "HAK-1",
                        diff_hash: &hash(),
                    };
                    reason(authorize(
                        &log,
                        &Ed25519Signer::new(audit_key),
                        &policy,
                        &req,
                        &t,
                        NOW,
                    ))
                })
            })
            .collect();
        handles.into_iter().map(|h| h.join().unwrap()).collect()
    });
    assert_eq!(
        results.iter().filter(|r| **r == "approved").count(),
        1,
        "{results:?}"
    );
}

#[test]
fn expired_and_overlong_are_rejected() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    let t = f.token("HAK-1", &hash(), "hakan", "n1", NOW);
    assert_eq!(reason(f.run(&t)), "expired");
    let t = f.token("HAK-1", &hash(), "hakan", "n2", NOW + MAX_TTL_SECS + 1);
    assert_eq!(reason(f.run(&t)), "ttl_too_long");
}

#[test]
fn wrong_diff_hash_or_issue_is_rejected() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    let t = f.token("HAK-1", "sha256:bbbb", "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run(&t)), "diff_hash_mismatch");
    let t = f.token("HAK-2", &hash(), "hakan", "n2", NOW + 600);
    assert_eq!(reason(f.run(&t)), "wrong_issue");
}

#[test]
fn tampered_token_fields_are_rejected() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    let mut t = f.token("HAK-1", "sha256:bbbb", "hakan", "n1", NOW + 600);
    t.diff_hash = hash();
    assert_eq!(reason(f.run(&t)), "invalid_signature");
}

#[test]
fn rejected_attempt_does_not_burn_nonce_and_all_decisions_are_audited() {
    let f = fx();
    f.file("HAK-1", "agent:dev");
    let bad = f.token("HAK-1", "sha256:bbbb", "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run(&bad)), "diff_hash_mismatch");
    assert_eq!(reason(f.run(&f.ok_token("n1"))), "approved");
    let v = Ed25519Verifier::new(f.audit_pk);
    assert_eq!(verify_chain(&f.db, &v).unwrap(), 3);
}

fn adc(args: &[&str], stdin: Option<&str>) -> (i32, String) {
    use std::io::Write;
    let mut c = Command::new(env!("CARGO_BIN_EXE_adc-core"))
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    c.stdin
        .take()
        .unwrap()
        .write_all(stdin.unwrap_or("").as_bytes())
        .unwrap();
    let o = c.wait_with_output().unwrap();
    (
        o.status.code().unwrap(),
        String::from_utf8_lossy(&o.stdout).into_owned(),
    )
}

#[test]
fn cli_request_sign_approve_and_selfapproval() {
    let d = tempfile::tempdir().unwrap();
    let p = |n: &str| d.path().join(n).to_str().unwrap().to_owned();
    let (hk, ak) = (key(), key());
    std::fs::write(p("hakan.pub"), hex::encode(hk.verifying_key().to_bytes())).unwrap();
    std::fs::write(p("audit.key"), hex::encode(ak.to_bytes())).unwrap();
    std::fs::write(p("audit.pub"), hex::encode(ak.verifying_key().to_bytes())).unwrap();
    let (db, hp, akey) = (p("audit.db"), p("hakan.pub"), p("audit.key"));
    let request = |id: &'static str, author: &'static str| {
        let (code, out) = adc(
            &[
                "hitl-request",
                "--db",
                &db,
                "--audit-key-file",
                &akey,
                "--id",
                id,
                "--author",
                author,
                "--action",
                "deploy",
                "--class",
                "Internal",
                "--tier",
                "T0",
                "--policy",
                "p1",
            ],
            None,
        );
        let hash = serde_json::from_str::<serde_json::Value>(&out)
            .map(|v| v["diff_hash"].as_str().unwrap().to_owned())
            .unwrap_or_default();
        (code, hash)
    };
    let sign = |id: &str, hash: &str, seed: &SigningKey| {
        let (c, tok) = adc(
            &[
                "sign-approval",
                "--issue",
                id,
                "--diff-hash",
                hash,
                "--approver",
                "hakan",
                "--ttl-secs",
                "600",
                "--key-stdin",
            ],
            Some(&hex::encode(seed.to_bytes())),
        );
        assert_eq!(c, 0);
        tok
    };
    let approve = |id: &str, hash: &str, token: &str| {
        adc(
            &[
                "approve",
                "--db",
                &db,
                "--audit-key-file",
                &akey,
                "--approver-pubkey-file",
                &hp,
                "--issue",
                id,
                "--diff-hash",
                hash,
                "--author",
                "agent:erfunden",
                "--token-stdin",
            ],
            Some(token),
        )
        .0
    };

    let (code, hash) = request("HAK-9", "agent:dev");
    assert_eq!(code, 0);
    assert_eq!(request("HAK-9", "agent:dev").0, 1, "zweite offene Anfrage");
    assert_eq!(approve("HAK-9", &hash, &sign("HAK-9", &hash, &ak)), 1);
    let token = sign("HAK-9", &hash, &hk);
    assert_eq!(approve("HAK-9", &hash, &token), 0);
    assert_eq!(approve("HAK-9", &hash, &token), 1);

    // Der Autor kommt aus der Kette: ein behauptetes `--author` hebt die Selbstfreigabe nicht auf.
    let (_, own) = request("HAK-10", "hakan");
    assert_eq!(approve("HAK-10", &own, &sign("HAK-10", &own, &hk)), 1);

    let (c, out) = adc(
        &["verify", "--db", &db, "--pubkey-file", &p("audit.pub")],
        None,
    );
    assert_eq!((c, out.trim()), (0, "OK: 6 entries verified"));
}
