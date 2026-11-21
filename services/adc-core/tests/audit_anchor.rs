use adc_core::audit::sign::Ed25519Signer;
use adc_core::audit::AuditLog;
use ed25519_dalek::SigningKey;
use std::path::{Path, PathBuf};
use std::process::Command;

struct Env {
    dir: tempfile::TempDir,
    db: PathBuf,
    keyfile: PathBuf,
    pk: String,
    signer: Ed25519Signer,
}

fn throwaway() -> SigningKey {
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    SigningKey::from_bytes(&seed)
}

fn setup(n: usize) -> Env {
    let dir = tempfile::tempdir().unwrap();
    let db = dir.path().join("audit.db");
    let key = throwaway();
    let keyfile = dir.path().join("seed");
    std::fs::write(&keyfile, hex::encode(key.to_bytes())).unwrap();
    let signer = Ed25519Signer::new(key.clone());
    let log = AuditLog::open(&db).unwrap();
    for i in 0..n {
        log.append(&signer, "ev", "core", &format!("{{\"i\":{i}}}"))
            .unwrap();
    }
    let pk = hex::encode(key.verifying_key().to_bytes());
    Env {
        dir,
        db,
        keyfile,
        pk,
        signer,
    }
}

fn code(args: &[&str]) -> i32 {
    Command::new(env!("CARGO_BIN_EXE_adc-core"))
        .args(args)
        .output()
        .unwrap()
        .status
        .code()
        .unwrap()
}

fn anchor(e: &Env, out: &Path) -> i32 {
    code(&[
        "anchor",
        "--db",
        e.db.to_str().unwrap(),
        "--key-file",
        e.keyfile.to_str().unwrap(),
        "--out",
        out.to_str().unwrap(),
    ])
}

fn verify(e: &Env, anchors: Option<&Path>) -> i32 {
    let mut a = vec!["verify", "--db", e.db.to_str().unwrap(), "--pubkey", &e.pk];
    if let Some(p) = anchors {
        a.extend(["--anchors", p.to_str().unwrap()]);
    }
    code(&a)
}

fn raw(p: &Path) -> rusqlite::Connection {
    let c = rusqlite::Connection::open(p).unwrap();
    c.execute_batch(
        "DROP TRIGGER IF EXISTS audit_no_update; DROP TRIGGER IF EXISTS audit_no_delete;",
    )
    .unwrap();
    c
}

#[test]
fn anchor_and_intact_chain_ok_and_without_anchors_unchanged() {
    let e = setup(4);
    let a = e.dir.path().join("a.jsonl");
    assert_eq!(anchor(&e, &a), 0);
    assert_eq!(verify(&e, Some(&a)), 0);
    assert_eq!(verify(&e, None), 0);
}

#[test]
fn anchors_are_appended_and_all_checked() {
    let e = setup(2);
    let a = e.dir.path().join("a.jsonl");
    assert_eq!(anchor(&e, &a), 0);
    AuditLog::open(&e.db)
        .unwrap()
        .append(&e.signer, "ev", "core", "{}")
        .unwrap();
    assert_eq!(anchor(&e, &a), 0);
    assert_eq!(std::fs::read_to_string(&a).unwrap().lines().count(), 2);
    assert_eq!(verify(&e, Some(&a)), 0);
}

#[test]
fn truncated_chain_is_detected() {
    let e = setup(5);
    let a = e.dir.path().join("a.jsonl");
    assert_eq!(anchor(&e, &a), 0);
    raw(&e.db)
        .execute("DELETE FROM audit WHERE seq>3", [])
        .unwrap();
    assert_eq!(verify(&e, None), 0, "Kuerzung ohne Anker unsichtbar");
    assert_eq!(verify(&e, Some(&a)), 1);
}

#[test]
fn replaced_entry_under_anchor_is_detected() {
    let e = setup(5);
    let a = e.dir.path().join("a.jsonl");
    assert_eq!(anchor(&e, &a), 0);
    // Kette ab Eintrag 4 neu aufbauen (mit gueltigem Schluessel): Kopf-Hash weicht ab
    raw(&e.db)
        .execute("DELETE FROM audit WHERE seq>=4", [])
        .unwrap();
    let log = AuditLog::open(&e.db).unwrap();
    log.append(&e.signer, "ev", "core", "other4").unwrap();
    log.append(&e.signer, "ev", "core", "other5").unwrap();
    assert_eq!(verify(&e, None), 0);
    assert_eq!(verify(&e, Some(&a)), 1);
}

#[test]
fn tampered_or_foreign_anchor_is_rejected() {
    let e = setup(3);
    let a = e.dir.path().join("a.jsonl");
    assert_eq!(anchor(&e, &a), 0);
    let line = std::fs::read_to_string(&a).unwrap();
    let t = e.dir.path().join("t.jsonl");
    std::fs::write(&t, line.replace("\"n\":3", "\"n\":2")).unwrap();
    assert_eq!(verify(&e, Some(&t)), 1);

    let other = Env {
        keyfile: e.dir.path().join("seed2"),
        ..setup(0)
    };
    std::fs::write(&other.keyfile, hex::encode(throwaway().to_bytes())).unwrap();
    let f = e.dir.path().join("f.jsonl");
    let rc = code(&[
        "anchor",
        "--db",
        e.db.to_str().unwrap(),
        "--key-file",
        other.keyfile.to_str().unwrap(),
        "--out",
        f.to_str().unwrap(),
    ]);
    assert_eq!(rc, 0);
    assert_eq!(verify(&e, Some(&f)), 1);
}

#[test]
fn anchor_on_prefix_allows_later_entries() {
    let e = setup(3);
    let a = e.dir.path().join("a.jsonl");
    assert_eq!(anchor(&e, &a), 0);
    let log = AuditLog::open(&e.db).unwrap();
    log.append(&e.signer, "ev", "core", "{}").unwrap();
    log.append(&e.signer, "ev", "core", "{}").unwrap();
    assert_eq!(verify(&e, Some(&a)), 0);
}

#[test]
fn truncated_anchor_file_is_not_detectable_locally() {
    let e = setup(2);
    let a = e.dir.path().join("a.jsonl");
    assert_eq!(anchor(&e, &a), 0);
    AuditLog::open(&e.db)
        .unwrap()
        .append(&e.signer, "ev", "core", "{}")
        .unwrap();
    assert_eq!(anchor(&e, &a), 0);
    raw(&e.db)
        .execute("DELETE FROM audit WHERE seq>2", [])
        .unwrap();
    let first = std::fs::read_to_string(&a).unwrap();
    std::fs::write(&a, format!("{}\n", first.lines().next().unwrap())).unwrap();
    // Nur die Git-Historie der Anker-Datei deckt das auf.
    assert_eq!(verify(&e, Some(&a)), 0);
}

#[test]
fn anchor_on_empty_log_fails() {
    let e = setup(0);
    assert_eq!(anchor(&e, &e.dir.path().join("a.jsonl")), 2);
}

/// Anker mit einem eigenen Schluessel (Hakan) statt dem Server-Schluessel: nur mit `--anchor-pubkey` pruefbar.
#[test]
fn anchors_signed_by_separate_key_need_anchor_pubkey() {
    let e = setup(3);
    let other = throwaway();
    let other_seed = e.dir.path().join("owner-seed");
    std::fs::write(&other_seed, hex::encode(other.to_bytes())).unwrap();
    let other_pk = hex::encode(other.verifying_key().to_bytes());
    let a = e.dir.path().join("owner-anchors.jsonl");
    assert_eq!(
        code(&[
            "anchor",
            "--db",
            e.db.to_str().unwrap(),
            "--key-file",
            other_seed.to_str().unwrap(),
            "--out",
            a.to_str().unwrap(),
        ]),
        0
    );
    assert_eq!(
        verify(&e, Some(&a)),
        1,
        "mit dem Ketten-Schluessel nicht pruefbar"
    );
    let base = [
        "verify",
        "--db",
        e.db.to_str().unwrap(),
        "--pubkey",
        &e.pk,
        "--anchors",
        a.to_str().unwrap(),
    ];
    let mut ok = base.to_vec();
    ok.extend(["--anchor-pubkey", &other_pk]);
    assert_eq!(code(&ok), 0);
    let wrong = hex::encode(throwaway().verifying_key().to_bytes());
    let mut bad = base.to_vec();
    bad.extend(["--anchor-pubkey", &wrong]);
    assert_eq!(code(&bad), 1);
}
