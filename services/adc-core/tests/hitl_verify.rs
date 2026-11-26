//! Nachpruefung der Freigaben (ADR-0035, Schritt 4). Faelschungen werden mit dem echten
//! Audit-Schluessel in die Kette geschrieben: die Kette bleibt gueltig, die Freigabe nicht.

mod common;

use adc_core::audit::sign::Ed25519Signer;
use adc_core::audit::AuditLog;
use adc_core::hitl::passkey::{authorize_passkey, Approvers};
use adc_core::hitl::request::{file_request, NewRequest};
use adc_core::hitl::token::ApprovalToken;
use adc_core::hitl::verify::verify_approvals;
use adc_core::hitl::{authorize, ApprovalPolicy, ApprovalRequest};
use common::*;
use ed25519_dalek::SigningKey;
use serde_json::{json, Value};
use std::path::PathBuf;
use std::process::Command;

fn now() -> u64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_secs()
}

fn key() -> SigningKey {
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    SigningKey::from_bytes(&seed)
}

fn public_hex(k: &SigningKey) -> String {
    hex::encode(k.verifying_key().to_bytes())
}

fn request<'a>(id: &'a str, author: &'a str) -> NewRequest<'a> {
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

struct Fx {
    _d: tempfile::TempDir,
    db: PathBuf,
    log: AuditLog,
    audit_key: SigningKey,
    audit: Ed25519Signer,
    hakan: SigningKey,
    device: Authenticator,
}

fn fx() -> Fx {
    let d = tempfile::tempdir().unwrap();
    let db = d.path().join("audit.db");
    let audit_key = key();
    Fx {
        log: AuditLog::open(&db).unwrap(),
        db,
        audit: Ed25519Signer::new(audit_key.clone()),
        audit_key,
        hakan: key(),
        device: Authenticator::new(),
        _d: d,
    }
}

impl Fx {
    fn approvers_file(&self, ed25519: &SigningKey) -> String {
        json!({
            "rp_id": RP, "origin": ORIGIN,
            "approvers": { "hakan": {
                "ed25519": public_hex(ed25519),
                "passkeys": [{ "credential_id": "cred-1", "spki": self.device.spki() }],
            } },
        })
        .to_string()
    }

    fn approvers(&self) -> Approvers {
        Approvers::from_json(&self.approvers_file(&self.hakan)).unwrap()
    }

    fn file(&self, id: &str, author: &str) -> String {
        file_request(&self.log, &self.audit, &request(id, author)).unwrap()
    }

    fn token(&self, signer: &SigningKey, id: &str, hash: &str, nonce: &str) -> ApprovalToken {
        let signer = Ed25519Signer::new(signer.clone());
        ApprovalToken::sign(&signer, id, hash, "hakan", nonce, now() + 600)
    }

    fn approve_token(&self, id: &str, hash: &str, nonce: &str) {
        let approver_key = self.hakan.verifying_key();
        let policy = ApprovalPolicy {
            approver_id: "hakan",
            approver_key: &approver_key,
            agent_keys: &[],
        };
        let req = ApprovalRequest {
            issue_id: id,
            diff_hash: hash,
        };
        let token = self.token(&self.hakan, id, hash, nonce);
        authorize(&self.log, &self.audit, &policy, &req, &token, now()).unwrap();
    }

    fn approve_passkey(&self, id: &str, hash: &str, nonce: &str) {
        let a = self.device.sign(&draft(id, hash, nonce, now() + 300));
        let req = ApprovalRequest {
            issue_id: id,
            diff_hash: hash,
        };
        authorize_passkey(&self.log, &self.audit, &self.approvers(), &req, &a, now()).unwrap();
    }

    fn raw(&self, event: &str, payload: &Value) {
        self.log
            .append(&self.audit, event, "x", &payload.to_string())
            .unwrap();
    }

    /// Gefaelschter Eintrag in der Form des echten Token-Wegs.
    fn forged(&self, signer: &SigningKey, id: &str, hash: &str, nonce: &str) -> Value {
        let proof: Value =
            serde_json::from_str(&self.token(signer, id, hash, nonce).to_json()).unwrap();
        json!({
            "v": 2, "issue_id": id, "diff_hash": hash, "author": "agent:dev",
            "approver": "hakan", "method": "token", "proof": proof,
        })
    }

    fn run(&self, approvers: &Approvers, from: i64) -> Value {
        verify_approvals(&self.db, &self.audit_key.verifying_key(), approvers, from)
    }

    fn reasons(&self) -> Vec<String> {
        let r = self.run(&self.approvers(), 1);
        let violations = r["violations"].as_array().unwrap();
        assert_eq!(r["ok"], violations.is_empty());
        violations
            .iter()
            .map(|v| v["reason"].as_str().unwrap().to_owned())
            .collect()
    }
}

#[test]
fn real_approvals_of_both_methods_pass_and_are_listed() {
    let f = fx();
    let h1 = f.file("HAK-1", "agent:dev");
    f.approve_token("HAK-1", &h1, "n1");
    let h2 = f.file("control:resume:a1:n", "hakan");
    f.approve_passkey("control:resume:a1:n", &h2, "n2");
    let r = f.run(&f.approvers(), 1);
    assert_eq!(
        (r["ok"].as_bool(), r["checked"].as_u64()),
        (Some(true), Some(2)),
        "{r}"
    );
    assert_eq!(
        r["approved"][0],
        json!({"seq": 2, "issue_id": "HAK-1", "diff_hash": h1, "approver": "hakan", "method": "token"})
    );
    assert_eq!(r["approved"][1]["method"], "passkey");
}

#[test]
fn entries_before_the_cutoff_are_not_checked() {
    let f = fx();
    f.raw(
        "hitl_approved",
        &json!({"issue_id": "ALT-1", "diff_hash": "x", "approver": "hakan"}),
    );
    assert_eq!(f.run(&f.approvers(), 2)["ok"], true);
    assert_eq!(f.reasons(), ["not_v2"]);
}

/// Wendet `change` auf eine sonst echte Freigabe an und liefert die Befunde.
fn tampered(change: impl FnOnce(&mut Value)) -> Vec<String> {
    let f = fx();
    let h = f.file("HAK-1", "agent:dev");
    let mut p = f.forged(&f.hakan, "HAK-1", &h, "n1");
    change(&mut p);
    f.raw("hitl_approved", &p);
    f.reasons()
}

#[test]
fn missing_or_altered_proof_is_found() {
    assert_eq!(tampered(|_| ()), Vec::<String>::new());
    type Change = fn(&mut Value);
    let cases: [(&str, Change); 6] = [
        ("missing_proof", |p| p["proof"] = Value::Null),
        ("unknown_method", |p| p["method"] = json!("board")),
        ("invalid_signature", |p| p["proof"]["nonce"] = json!("n9")),
        ("proof_mismatch", |p| p["diff_hash"] = json!("sha256:z")),
        ("wrong_approver", |p| p["approver"] = json!("eve")),
        ("author_mismatch", |p| p["author"] = json!("agent:qm")),
    ];
    for (reason, change) in cases {
        assert_eq!(tampered(change), [reason]);
    }
}

#[test]
fn foreign_key_is_found_for_both_methods() {
    let mut f = fx();
    let h = f.file("HAK-1", "agent:dev");
    f.raw("hitl_approved", &f.forged(&key(), "HAK-1", &h, "n1"));
    assert_eq!(f.reasons(), ["invalid_signature"]);

    let trusted = std::mem::replace(&mut f.device, Authenticator::new());
    let h = f.file("HAK-2", "agent:dev");
    f.approve_passkey("HAK-2", &h, "n2");
    f.device = trusted;
    assert_eq!(f.reasons(), ["invalid_signature", "invalid_signature"]);
}

#[test]
fn the_audit_key_is_never_an_approver_key() {
    let f = fx();
    let h = f.file("HAK-1", "agent:dev");
    f.raw("hitl_approved", &f.forged(&f.audit_key, "HAK-1", &h, "n1"));
    let approvers = Approvers::from_json(&f.approvers_file(&f.audit_key)).unwrap();
    assert_eq!(
        f.run(&approvers, 1)["violations"][0]["reason"],
        "approver_key_is_agent_key"
    );
}

#[test]
fn approval_needs_an_earlier_request_with_a_matching_hash() {
    let f = fx();
    let fields = request("HAK-1", "agent:dev");
    let h = adc_core::hitl::request::request_hash(&fields);
    f.raw("hitl_approved", &f.forged(&f.hakan, "HAK-1", &h, "n1"));
    f.file("HAK-1", "agent:dev");
    assert_eq!(f.reasons(), ["unknown_request"]);

    // Angezeigte Aktion ausgetauscht, Hash behalten.
    let f = fx();
    f.raw(
        "hitl_request",
        &json!({
            "v": 2, "issue_id": "HAK-1", "diff_hash": h, "author": "agent:dev", "action": "delete",
            "class": "Internal", "tier": "T0", "policy": "p1", "risk": "low",
        }),
    );
    f.raw("hitl_approved", &f.forged(&f.hakan, "HAK-1", &h, "n1"));
    assert_eq!(f.reasons(), ["request_hash_mismatch"]);
}

#[test]
fn a_nonce_and_a_request_are_decided_only_once() {
    let f = fx();
    let h = f.file("HAK-1", "agent:dev");
    f.approve_token("HAK-1", &h, "n1");
    f.raw("hitl_approved", &f.forged(&f.hakan, "HAK-1", &h, "n2"));
    assert_eq!(f.reasons(), ["already_decided"]);
    f.file("HAK-1", "agent:dev");
    f.raw("hitl_approved", &f.forged(&f.hakan, "HAK-1", &h, "n1"));
    assert_eq!(f.reasons(), ["already_decided", "replay"]);
}

#[test]
fn a_denial_conflicts_with_an_approval_in_either_order() {
    for deny in [
        json!({"issue_id": "HAK-1"}),
        json!({"issue_id": "HAK-1", "diff_hash": request_hash_of_hak1()}),
    ] {
        let f = fx();
        let h = f.file("HAK-1", "agent:dev");
        f.approve_token("HAK-1", &h, "n1");
        f.raw("hitl_denied", &deny);
        assert_eq!(f.reasons(), ["conflicting_decision"]);

        let f = fx();
        let h = f.file("HAK-1", "agent:dev");
        f.raw("hitl_denied", &deny);
        f.raw("hitl_approved", &f.forged(&f.hakan, "HAK-1", &h, "n1"));
        assert_eq!(f.reasons(), ["already_decided"]);
    }
}

fn request_hash_of_hak1() -> String {
    adc_core::hitl::request::request_hash(&request("HAK-1", "agent:dev"))
}

#[test]
fn forged_self_approval_is_found() {
    let f = fx();
    let h = f.file("HAK-1", "hakan");
    let mut p = f.forged(&f.hakan, "HAK-1", &h, "n1");
    p["author"] = json!("hakan");
    f.raw("hitl_approved", &p);
    assert_eq!(f.reasons(), ["self_approval"]);
}

#[test]
fn approval_outside_its_validity_is_found() {
    for (expires, reason) in [
        (now() - 3600, "expired"),
        (now() + 8 * 86400, "ttl_too_long"),
    ] {
        let f = fx();
        let h = f.file("HAK-1", "agent:dev");
        let signer = Ed25519Signer::new(f.hakan.clone());
        let outdated = ApprovalToken::sign(&signer, "HAK-1", &h, "hakan", "n1", expires);
        let mut p = f.forged(&f.hakan, "HAK-1", &h, "n1");
        p["proof"] = serde_json::from_str(&outdated.to_json()).unwrap();
        f.raw("hitl_approved", &p);
        assert_eq!(f.reasons(), [reason]);
    }
}

#[test]
fn a_broken_chain_fails_without_listing_approvals() {
    let f = fx();
    let h = f.file("HAK-1", "agent:dev");
    f.approve_token("HAK-1", &h, "n1");
    let r = verify_approvals(&f.db, &key().verifying_key(), &f.approvers(), 1);
    assert_eq!(
        (r["ok"].as_bool(), &r["approved"]),
        (Some(false), &json!([]))
    );
    assert!(r["error"].as_str().unwrap().contains("signature"));
}

#[test]
fn cli_exit_code_and_json() {
    let f = fx();
    let dir = f.db.parent().unwrap();
    let approvers = dir.join("approvers.json");
    std::fs::write(&approvers, f.approvers_file(&f.hakan)).unwrap();
    let h = f.file("HAK-1", "agent:dev");
    f.approve_token("HAK-1", &h, "n1");
    let run = |from: Option<&str>| {
        let pk = public_hex(&f.audit_key);
        let mut args = vec![
            "verify-approvals",
            "--db",
            f.db.to_str().unwrap(),
            "--pubkey",
            &pk,
            "--approvers",
            approvers.to_str().unwrap(),
        ];
        if let Some(from) = from {
            args.extend(["--from", from]);
        }
        let out = Command::new(env!("CARGO_BIN_EXE_adc-core"))
            .args(args)
            .output()
            .unwrap();
        (
            out.status.code().unwrap(),
            serde_json::from_slice::<Value>(&out.stdout).unwrap_or(Value::Null),
        )
    };
    assert_eq!(run(None).0, 2, "ohne Stichtag keine Pruefung");
    let (code, r) = run(Some("1"));
    assert_eq!((code, r["checked"].as_u64()), (0, Some(1)));
    f.raw("hitl_approved", &json!({"v": 2}));
    let (code, r) = run(Some("1"));
    assert_eq!((code, r["ok"].as_bool()), (1, Some(false)));
}
