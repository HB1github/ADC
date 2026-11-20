use adc_core::audit::sign::{Ed25519Signer, Ed25519Verifier};
use adc_core::audit::verify::verify_chain;
use adc_core::audit::AuditLog;
use adc_core::hitl::token::ApprovalToken;
use adc_core::hitl::{authorize, ApprovalPolicy, ApprovalRequest, HitlError, MAX_TTL_SECS};
use ed25519_dalek::{SigningKey, VerifyingKey};
use std::path::PathBuf;
use std::process::{Command, Stdio};

const NOW: u64 = 1_800_000_000;
const HASH: &str = "sha256:aaaa";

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
    fn run(
        &self,
        author: &str,
        t: &ApprovalToken,
        approver_key: Option<&VerifyingKey>,
    ) -> Result<(), HitlError> {
        let agents = [self.audit_pk];
        let policy = ApprovalPolicy {
            approver_id: "hakan",
            approver_key: approver_key.unwrap_or(&self.hakan_pk),
            agent_keys: &agents,
        };
        let req = ApprovalRequest {
            issue_id: "HAK-1",
            diff_hash: HASH,
            author,
        };
        authorize(&self.db, &self.log, &self.audit, &policy, &req, t, NOW)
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
fn valid_token_approves_and_is_audited() {
    let f = fx();
    let t = f.token("HAK-1", HASH, "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run("agent:dev", &t, None)), "approved");
    let v = Ed25519Verifier::new(f.audit_pk);
    assert_eq!(verify_chain(&f.db, &v).unwrap(), 1);
}

#[test]
fn token_json_roundtrip() {
    let f = fx();
    let t = f.token("HAK-1", HASH, "hakan", "n1", NOW + 600);
    assert_eq!(ApprovalToken::from_json(&t.to_json()), Some(t));
}

#[test]
fn agent_cannot_self_approve_with_own_key() {
    let f = fx();
    let t = ApprovalToken::sign(&f.audit, "HAK-1", HASH, "hakan", "n1", NOW + 600);
    assert_eq!(
        reason(f.run("agent:dev", &t, Some(&f.audit_pk))),
        "approver_key_is_agent_key"
    );
}

#[test]
fn agent_signed_token_fails_against_hakan_key() {
    let f = fx();
    let t = ApprovalToken::sign(&f.audit, "HAK-1", HASH, "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run("agent:dev", &t, None)), "invalid_signature");
}

#[test]
fn author_equals_approver_is_rejected() {
    let f = fx();
    let t = f.token("HAK-1", HASH, "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run("hakan", &t, None)), "self_approval");
}

#[test]
fn agent_identity_as_approver_is_rejected() {
    let f = fx();
    let t = f.token("HAK-1", HASH, "agent:dev", "n1", NOW + 600);
    let agents = [f.audit_pk];
    let policy = ApprovalPolicy {
        approver_id: "agent:dev",
        approver_key: &f.hakan_pk,
        agent_keys: &agents,
    };
    let req = ApprovalRequest {
        issue_id: "HAK-1",
        diff_hash: HASH,
        author: "agent:qm",
    };
    let r = authorize(&f.db, &f.log, &f.audit, &policy, &req, &t, NOW);
    assert_eq!(reason(r), "self_approval");
}

#[test]
fn replay_is_rejected() {
    let f = fx();
    let t = f.token("HAK-1", HASH, "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run("agent:dev", &t, None)), "approved");
    assert_eq!(reason(f.run("agent:dev", &t, None)), "replay");
}

#[test]
fn expired_and_overlong_are_rejected() {
    let f = fx();
    let t = f.token("HAK-1", HASH, "hakan", "n1", NOW);
    assert_eq!(reason(f.run("agent:dev", &t, None)), "expired");
    let t = f.token("HAK-1", HASH, "hakan", "n2", NOW + MAX_TTL_SECS + 1);
    assert_eq!(reason(f.run("agent:dev", &t, None)), "ttl_too_long");
}

#[test]
fn wrong_diff_hash_or_issue_is_rejected() {
    let f = fx();
    let t = f.token("HAK-1", "sha256:bbbb", "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run("agent:dev", &t, None)), "diff_hash_mismatch");
    let t = f.token("HAK-2", HASH, "hakan", "n2", NOW + 600);
    assert_eq!(reason(f.run("agent:dev", &t, None)), "wrong_issue");
}

#[test]
fn tampered_token_fields_are_rejected() {
    let f = fx();
    let mut t = f.token("HAK-1", "sha256:bbbb", "hakan", "n1", NOW + 600);
    t.diff_hash = HASH.into();
    assert_eq!(reason(f.run("agent:dev", &t, None)), "invalid_signature");
}

#[test]
fn rejected_attempt_does_not_burn_nonce_and_all_decisions_are_audited() {
    let f = fx();
    let bad = f.token("HAK-1", "sha256:bbbb", "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run("agent:dev", &bad, None)), "diff_hash_mismatch");
    let ok = f.token("HAK-1", HASH, "hakan", "n1", NOW + 600);
    assert_eq!(reason(f.run("agent:dev", &ok, None)), "approved");
    let v = Ed25519Verifier::new(f.audit_pk);
    assert_eq!(verify_chain(&f.db, &v).unwrap(), 2);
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
fn cli_sign_approve_and_selfapproval() {
    let d = tempfile::tempdir().unwrap();
    let p = |n: &str| d.path().join(n).to_str().unwrap().to_owned();
    let (hk, ak) = (key(), key());
    std::fs::write(p("hakan.pub"), hex::encode(hk.verifying_key().to_bytes())).unwrap();
    std::fs::write(p("audit.key"), hex::encode(ak.to_bytes())).unwrap();
    std::fs::write(p("audit.pub"), hex::encode(ak.verifying_key().to_bytes())).unwrap();
    let (db, hp, akey) = (p("audit.db"), p("hakan.pub"), p("audit.key"));
    let seed = hex::encode(hk.to_bytes());

    let (c, tok) = adc(
        &[
            "sign-approval",
            "--issue",
            "HAK-9",
            "--diff-hash",
            "sha256:cc",
            "--approver",
            "hakan",
            "--ttl-secs",
            "600",
            "--key-stdin",
        ],
        Some(&seed),
    );
    assert_eq!(c, 0);
    let base = [
        "approve",
        "--db",
        &db,
        "--audit-key-file",
        &akey,
        "--approver-pubkey-file",
        &hp,
        "--issue",
        "HAK-9",
        "--diff-hash",
        "sha256:cc",
        "--token-stdin",
    ];
    let with_author = |a: &'static str| [&base[..], &["--author", a]].concat();

    assert_eq!(adc(&with_author("hakan"), Some(&tok)).0, 1);
    assert_eq!(adc(&with_author("agent:dev"), Some(&tok)).0, 0);
    assert_eq!(adc(&with_author("agent:dev"), Some(&tok)).0, 1);

    let (c, self_tok) = adc(
        &[
            "sign-approval",
            "--issue",
            "HAK-9",
            "--diff-hash",
            "sha256:cc",
            "--approver",
            "hakan",
            "--ttl-secs",
            "600",
            "--key-stdin",
        ],
        Some(&hex::encode(ak.to_bytes())),
    );
    assert_eq!(c, 0);
    assert_eq!(adc(&with_author("agent:dev"), Some(&self_tok)).0, 1);

    let (c, out) = adc(
        &["verify", "--db", &db, "--pubkey-file", &p("audit.pub")],
        None,
    );
    assert_eq!((c, out.trim()), (0, "OK: 4 entries verified"));
}
