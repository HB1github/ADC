use adc_core::audit::sign::{Ed25519Signer, Ed25519Verifier};
use adc_core::audit::verify::{verify_chain, VerifyError};
use adc_core::audit::AuditLog;
use ed25519_dalek::SigningKey;
use std::path::{Path, PathBuf};
use std::process::Command;

fn throwaway_key() -> SigningKey {
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    SigningKey::from_bytes(&seed)
}

fn build_log(n: usize) -> (tempfile::TempDir, PathBuf, Ed25519Signer, Ed25519Verifier) {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("audit.db");
    let key = throwaway_key();
    let signer = Ed25519Signer::new(key.clone());
    let verifier = Ed25519Verifier::new(key.verifying_key());
    let log = AuditLog::open(&path).unwrap();
    for i in 0..n {
        log.append(
            &signer,
            "state_change",
            "agent:research",
            &format!("{{\"i\":{i}}}"),
        )
        .unwrap();
    }
    (dir, path, signer, verifier)
}

fn raw(path: &Path) -> rusqlite::Connection {
    rusqlite::Connection::open(path).unwrap()
}

#[test]
fn intact_chain_verifies() {
    let (_d, path, _s, v) = build_log(5);
    assert_eq!(verify_chain(&path, &v).unwrap(), 5);
}

#[test]
fn empty_log_verifies() {
    let (_d, path, _s, v) = build_log(0);
    assert_eq!(verify_chain(&path, &v).unwrap(), 0);
}

#[test]
fn append_only_triggers_block_update_and_delete() {
    let (_d, path, _s, _v) = build_log(2);
    let c = raw(&path);
    assert!(c
        .execute("UPDATE audit SET actor='x' WHERE seq=1", [])
        .is_err());
    assert!(c.execute("DELETE FROM audit WHERE seq=1", []).is_err());
}

#[test]
fn modified_payload_is_detected() {
    let (_d, path, _s, v) = build_log(5);
    let c = raw(&path);
    c.execute_batch("DROP TRIGGER audit_no_update;").unwrap();
    c.execute("UPDATE audit SET payload='{\"i\":99}' WHERE seq=3", [])
        .unwrap();
    drop(c);
    assert!(matches!(
        verify_chain(&path, &v),
        Err(VerifyError::HashMismatch { seq: 3 })
    ));
}

#[test]
fn recomputed_hash_without_key_fails_signature() {
    let (_d, path, _s, v) = build_log(3);
    let c = raw(&path);
    c.execute_batch("DROP TRIGGER audit_no_update;").unwrap();
    let (ts, prev): (i64, String) = c
        .query_row("SELECT ts, prev_hash FROM audit WHERE seq=2", [], |r| {
            Ok((r.get(0)?, r.get(1)?))
        })
        .unwrap();
    let h = adc_core::audit::chain::entry_hash(
        2,
        ts,
        "ed25519",
        "state_change",
        "agent:research",
        "evil",
        &hex::decode(prev).unwrap(),
    );
    c.execute(
        "UPDATE audit SET payload='evil', hash=?1 WHERE seq=2",
        [hex::encode(h)],
    )
    .unwrap();
    drop(c);
    let err = verify_chain(&path, &v).unwrap_err();
    assert!(matches!(
        err,
        VerifyError::BadSignature { seq: 2 } | VerifyError::BrokenLink { seq: 3 }
    ));
}

#[test]
fn deleted_row_is_detected() {
    let (_d, path, _s, v) = build_log(5);
    let c = raw(&path);
    c.execute_batch("DROP TRIGGER audit_no_delete;").unwrap();
    c.execute("DELETE FROM audit WHERE seq=3", []).unwrap();
    drop(c);
    assert!(verify_chain(&path, &v).is_err());
}

#[test]
fn foreign_key_signature_is_rejected() {
    let (_d, path, _s, _v) = build_log(2);
    let other = Ed25519Verifier::new(throwaway_key().verifying_key());
    assert!(matches!(
        verify_chain(&path, &other),
        Err(VerifyError::BadSignature { seq: 1 })
    ));
}

fn run_cli(path: &Path, pk: &str) -> i32 {
    Command::new(env!("CARGO_BIN_EXE_adc-core"))
        .args(["verify", "--db", path.to_str().unwrap(), "--pubkey", pk])
        .output()
        .unwrap()
        .status
        .code()
        .unwrap()
}

#[test]
fn cli_exit_codes() {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("audit.db");
    let key = throwaway_key();
    let signer = Ed25519Signer::new(key.clone());
    let log = AuditLog::open(&path).unwrap();
    for i in 0..3 {
        log.append(
            &signer,
            "policy_decision",
            "core",
            &format!("{{\"i\":{i}}}"),
        )
        .unwrap();
    }
    drop(log);
    let pk = hex::encode(key.verifying_key().to_bytes());
    assert_eq!(run_cli(&path, &pk), 0);

    let c = raw(&path);
    c.execute_batch("DROP TRIGGER audit_no_update;").unwrap();
    c.execute("UPDATE audit SET actor='attacker' WHERE seq=2", [])
        .unwrap();
    drop(c);
    assert_eq!(run_cli(&path, &pk), 1);
}

#[test]
fn cli_usage_error_is_exit_2() {
    let code = Command::new(env!("CARGO_BIN_EXE_adc-core"))
        .arg("bogus")
        .output()
        .unwrap()
        .status
        .code();
    assert_eq!(code, Some(2));
}
