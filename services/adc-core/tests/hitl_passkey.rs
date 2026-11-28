//! Passkey-Weg (ADR-0035, Schritt 3). Der gemeinsame Testvektor stammt aus `webauthn.ts`.

mod common;

use adc_core::audit::sign::{Ed25519Signer, Ed25519Verifier};
use adc_core::audit::verify::verify_chain;
use adc_core::audit::AuditLog;
use adc_core::hitl::passkey::{authorize_passkey, challenge_for, Approvers, PasskeyAssertion};
use adc_core::hitl::request::{file_request, NewRequest};
use adc_core::hitl::{ApprovalRequest, HitlError, MAX_TTL_SECS};
use common::*;
use ed25519_dalek::SigningKey;
use serde_json::{json, Value};
use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, Stdio};

const NOW: u64 = 1_800_000_000;
struct Fx {
    _d: tempfile::TempDir,
    db: PathBuf,
    log: AuditLog,
    audit: Ed25519Signer,
    audit_key: SigningKey,
    device: Authenticator,
    approvers: Approvers,
}

fn fx() -> Fx {
    let d = tempfile::tempdir().unwrap();
    let db = d.path().join("audit.db");
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    let audit_key = SigningKey::from_bytes(&seed);
    let device = Authenticator::new();
    Fx {
        log: AuditLog::open(&db).unwrap(),
        db,
        audit: Ed25519Signer::new(audit_key.clone()),
        audit_key,
        approvers: Approvers::from_json(&approvers_json("hakan", &device.spki())).unwrap(),
        device,
        _d: d,
    }
}

impl Fx {
    fn file(&self, id: &str, author: &str) -> String {
        let request = NewRequest {
            id,
            author,
            action: "deploy",
            class: "Internal",
            tier: "T0",
            policy: "p1",
            risk: "low",
            context_sha256: "",
        };
        file_request(&self.log, &self.audit, &request).unwrap()
    }

    fn approve(&self, id: &str, hash: &str, a: &PasskeyAssertion) -> &'static str {
        let req = ApprovalRequest {
            issue_id: id,
            diff_hash: hash,
        };
        match authorize_passkey(&self.log, &self.audit, &self.approvers, &req, a, NOW) {
            Ok(()) => "approved",
            Err(HitlError::Rejected(r)) => r,
            Err(HitlError::Db(e)) => panic!("{e}"),
        }
    }

    fn last(&self) -> (String, String, Value) {
        let c = rusqlite::Connection::open(&self.db).unwrap();
        c.query_row(
            "SELECT event_type, actor, payload FROM audit ORDER BY seq DESC LIMIT 1",
            [],
            |r| Ok((r.get(0)?, r.get(1)?, r.get::<_, String>(2)?)),
        )
        .map(|(e, a, p)| (e, a, serde_json::from_str(&p).unwrap()))
        .unwrap()
    }
}

fn vector() -> Value {
    serde_json::from_str(include_str!("fixtures/passkey_vector.json")).unwrap()
}

#[test]
fn shared_vector_from_webauthn_ts_verifies() {
    let v = vector();
    let text = |k: &str| v[k].as_str().unwrap().to_owned();
    let (id, hash, nonce) = (text("issue_id"), text("diff_hash"), text("nonce"));
    let expires = v["expires"].as_u64().unwrap();
    assert_eq!(
        challenge_for(&id, &hash, expires, &nonce),
        text("challenge")
    );
    let file = json!({
        "rp_id": v["rp_id"], "origin": v["origin"],
        "approvers": { "hakan": { "passkeys": [{ "credential_id": "cred-1", "spki": v["spki"] }] } },
    });
    let approvers = Approvers::from_json(&file.to_string()).unwrap();
    let req = ApprovalRequest {
        issue_id: &id,
        diff_hash: &hash,
    };
    assert_eq!(approvers.verify(&req, &parse(&v["assertion"])), Ok("hakan"));
}

#[test]
fn valid_assertion_approves_and_records_a_checkable_proof() {
    let f = fx();
    let h = f.file("HAK-1", "agent:dev");
    let a = f.device.sign(&draft("HAK-1", &h, "n1", NOW + 300));
    assert_eq!(f.approve("HAK-1", &h, &a), "approved");
    let v = Ed25519Verifier::new(f.audit_key.verifying_key());
    assert_eq!(verify_chain(&f.db, &v).unwrap(), 2);
    let (event, actor, p) = f.last();
    assert_eq!((event.as_str(), actor.as_str()), ("hitl_approved", "hakan"));
    assert_eq!(
        (p["v"].as_u64(), p["method"].as_str()),
        (Some(2), Some("passkey"))
    );
    assert_eq!(
        (p["author"].as_str(), p["approver"].as_str()),
        (Some("agent:dev"), Some("hakan"))
    );
    let req = ApprovalRequest {
        issue_id: "HAK-1",
        diff_hash: &h,
    };
    assert_eq!(f.approvers.verify(&req, &parse(&p["proof"])), Ok("hakan"));
}

#[test]
fn every_deviation_is_rejected_and_audited() {
    let f = fx();
    let h = f.file("HAK-1", "agent:dev");
    let good = draft("HAK-1", &h, "n1", NOW + 300);
    let cases = [
        (
            "wrong_type",
            Draft {
                kind: "webauthn.create",
                ..good.clone()
            },
        ),
        (
            "challenge_mismatch",
            Draft {
                challenge: challenge_for("HAK-1", "sha256:z", NOW + 300, "n1"),
                ..good.clone()
            },
        ),
        (
            "challenge_mismatch",
            Draft {
                nonce: "n2".into(),
                ..good.clone()
            },
        ),
        (
            "challenge_mismatch",
            Draft {
                expires: NOW + 900,
                ..good.clone()
            },
        ),
        (
            "origin_mismatch",
            Draft {
                origin: "http://evil.example",
                ..good.clone()
            },
        ),
        (
            "cross_origin",
            Draft {
                cross_origin: true,
                ..good.clone()
            },
        ),
        (
            "rpid_mismatch",
            Draft {
                rp: "evil.example",
                ..good.clone()
            },
        ),
        (
            "user_not_present",
            Draft {
                flags: 0x04,
                ..good.clone()
            },
        ),
        (
            "user_not_verified",
            Draft {
                flags: 0x01,
                ..good.clone()
            },
        ),
        ("expired", draft("HAK-1", &h, "n1", NOW)),
        (
            "ttl_too_long",
            draft("HAK-1", &h, "n1", NOW + MAX_TTL_SECS + 1),
        ),
        ("malformed_assertion", draft("HAK-1", &h, "", NOW + 300)),
    ];
    for (reason, d) in cases {
        assert_eq!(f.approve("HAK-1", &h, &f.device.sign(&d)), reason);
        let (event, _, p) = f.last();
        assert_eq!(
            (event.as_str(), p["reason"].as_str()),
            ("hitl_rejected", Some(reason))
        );
    }
    let foreign = Authenticator::new().sign(&good);
    assert_eq!(f.approve("HAK-1", &h, &foreign), "invalid_signature");
    let mut unknown = f.device.sign(&good);
    unknown.credential_id = "cred-2".into();
    assert_eq!(f.approve("HAK-1", &h, &unknown), "wrong_credential");
    // Fehlversuche verbrauchen die Nonce nicht.
    assert_eq!(f.approve("HAK-1", &h, &f.device.sign(&good)), "approved");
}

#[test]
fn only_es256_keys_are_accepted() {
    let mut f = fx();
    let mut ed25519 = hex::decode("302a300506032b6570032100").unwrap();
    ed25519.extend_from_slice(&f.audit_key.verifying_key().to_bytes());
    f.approvers = Approvers::from_json(&approvers_json("hakan", &b64(&ed25519))).unwrap();
    let h = f.file("HAK-1", "agent:dev");
    let a = f.device.sign(&draft("HAK-1", &h, "n1", NOW + 300));
    assert_eq!(f.approve("HAK-1", &h, &a), "key_not_es256");
}

#[test]
fn request_comes_from_the_chain_and_a_nonce_works_once() {
    let f = fx();
    let h = f.file("HAK-1", "agent:dev");
    let a = f.device.sign(&draft("HAK-2", &h, "n0", NOW + 300));
    assert_eq!(f.approve("HAK-2", &h, &a), "unknown_request");
    let a = f.device.sign(&draft("HAK-1", &h, "n1", NOW + 300));
    assert_eq!(f.approve("HAK-1", &h, &a), "approved");
    f.file("HAK-1", "agent:dev");
    assert_eq!(f.approve("HAK-1", &h, &a), "replay");
}

#[test]
fn self_approval_is_allowed_only_for_control_resume() {
    let f = fx();
    for (id, expected) in [
        ("HAK-1", "self_approval"),
        ("control:pause:a1:n", "self_approval"),
        ("control:resume:a1:n", "approved"),
    ] {
        let h = f.file(id, "hakan");
        let a = f.device.sign(&draft(id, &h, id, NOW + 300));
        assert_eq!(f.approve(id, &h, &a), expected, "{id}");
    }
}

#[test]
fn an_agent_is_never_an_approver() {
    let mut f = fx();
    f.approvers = Approvers::from_json(&approvers_json("agent:dev", &f.device.spki())).unwrap();
    let id = "control:resume:a1:n";
    let h = f.file(id, "agent:dev");
    let a = f.device.sign(&draft(id, &h, "n1", NOW + 300));
    assert_eq!(f.approve(id, &h, &a), "self_approval");
}

#[test]
fn ambiguous_or_incomplete_approvers_file_is_refused() {
    let key = json!({"passkeys": [{"credential_id": "c", "spki": "x"}]});
    let twice = json!({"rp_id": RP, "origin": ORIGIN, "approvers": {"a": key, "b": key}});
    assert!(Approvers::from_json(&twice.to_string()).is_none());
    let no_origin = json!({"rp_id": RP, "approvers": {"a": key}});
    assert!(Approvers::from_json(&no_origin.to_string()).is_none());
}

fn adc(args: &[&str], stdin: &str) -> i32 {
    let mut child = Command::new(env!("CARGO_BIN_EXE_adc-core"))
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .unwrap();
    let _ = child.stdin.take().unwrap().write_all(stdin.as_bytes());
    child.wait().unwrap().code().unwrap()
}

#[test]
fn cli_approve_passkey_and_audit_append_lock() {
    let f = fx();
    let dir = f.db.parent().unwrap();
    let key_file = dir.join("audit.key");
    std::fs::write(&key_file, hex::encode(f.audit_key.to_bytes())).unwrap();
    let approvers_file = dir.join("approvers.json");
    std::fs::write(&approvers_file, approvers_json("hakan", &f.device.spki())).unwrap();
    let (db, key) = (f.db.to_str().unwrap(), key_file.to_str().unwrap());

    let append = |event: &str| {
        adc(
            &[
                "audit-append",
                "--db",
                db,
                "--audit-key-file",
                key,
                "--event-type",
                event,
                "--actor",
                "x",
                "--payload",
                "{}",
            ],
            "",
        )
    };
    assert_eq!(append("hitl_approved"), 1);
    assert_eq!(append("hitl_request"), 1);
    assert_eq!(append("hitl_rejected"), 0);
    assert_eq!(f.last().0, "hitl_rejected");

    let h = f.file("HAK-1", "agent:dev");
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_secs();
    let a = f.device.sign(&draft("HAK-1", &h, "n1", now + 300));
    let args = [
        "approve-passkey",
        "--db",
        db,
        "--audit-key-file",
        key,
        "--approvers",
        approvers_file.to_str().unwrap(),
        "--issue",
        "HAK-1",
        "--diff-hash",
        &h,
    ];
    assert_eq!(adc(&args, "kein json"), 2);
    assert_eq!(adc(&args, &a.to_json().to_string()), 0);
    assert_eq!(f.last().0, "hitl_approved");
    assert_eq!(adc(&args, &a.to_json().to_string()), 1);
}
