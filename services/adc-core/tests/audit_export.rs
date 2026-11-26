use adc_core::audit::sign::Ed25519Signer;
use adc_core::audit::AuditLog;
use ed25519_dalek::SigningKey;
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};

/// Waehrend des Exports haengen andere Dienste weiter an: Anzahl und Eintraege muessen
/// trotzdem denselben Stand zeigen (die Linear-Bridge verwirft den Export sonst).
#[test]
fn export_is_consistent_while_appending() {
    let dir = tempfile::tempdir().unwrap();
    let db = dir.path().join("audit.db");
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    let key = SigningKey::from_bytes(&seed);
    let pk = hex::encode(key.verifying_key().to_bytes());
    let signer = Ed25519Signer::new(key.clone());
    let log = AuditLog::open(&db).unwrap();
    for _ in 0..1000 {
        log.append(&signer, "ev", "core", "{}").unwrap();
    }

    let stop = AtomicBool::new(false);
    std::thread::scope(|s| {
        s.spawn(|| {
            let log = AuditLog::open(&db).unwrap();
            let signer = Ed25519Signer::new(key.clone());
            while !stop.load(Ordering::Relaxed) {
                log.append(&signer, "ev", "core", "{}").unwrap();
                std::thread::sleep(std::time::Duration::from_millis(2));
            }
        });
        let exports: Vec<_> = (0..3)
            .map(|_| {
                Command::new(env!("CARGO_BIN_EXE_adc-core"))
                    .args(["audit-export", "--db", db.to_str().unwrap()])
                    .args(["--pubkey", &pk, "--limit", "-1"])
                    .output()
                    .unwrap()
            })
            .collect();
        stop.store(true, Ordering::Relaxed);
        for out in exports {
            let v: serde_json::Value = serde_json::from_slice(&out.stdout).unwrap();
            assert_eq!(v["verify"]["ok"], true);
            assert_eq!(
                v["verify"]["entries"].as_u64().unwrap() as usize,
                v["events"].as_array().unwrap().len()
            );
        }
    });
}
