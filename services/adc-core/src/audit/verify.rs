use super::chain::{entry_hash, GENESIS_PREV};
use super::sign::AuditVerifier;
use rusqlite::{Connection, OpenFlags};
use std::fmt;
use std::path::Path;

#[derive(Debug)]
pub enum VerifyError {
    Db(String),
    SeqGap { expected: i64, found: i64 },
    BrokenLink { seq: i64 },
    HashMismatch { seq: i64 },
    BadSignature { seq: i64 },
}

impl fmt::Display for VerifyError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Db(e) => write!(f, "db error: {e}"),
            Self::SeqGap { expected, found } => {
                write!(f, "sequence gap: expected {expected}, found {found}")
            }
            Self::BrokenLink { seq } => write!(f, "broken hash link at seq {seq}"),
            Self::HashMismatch { seq } => write!(f, "hash mismatch at seq {seq}"),
            Self::BadSignature { seq } => write!(f, "bad signature at seq {seq}"),
        }
    }
}

impl From<rusqlite::Error> for VerifyError {
    fn from(e: rusqlite::Error) -> Self {
        Self::Db(e.to_string())
    }
}

/// Prueft Sequenz, Verkettung, Hash und Signatur jeder Zeile; liefert die Anzahl geprueften Eintraege.
/// Grenze: Abschneiden am Kettenende ist ohne externen Anker (erwarteter Kopf-Hash) nicht erkennbar.
pub fn verify_chain(path: &Path, verifier: &dyn AuditVerifier) -> Result<u64, VerifyError> {
    let conn = Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_ONLY)?;
    let mut stmt = conn.prepare(
        "SELECT seq, ts, alg, event_type, actor, payload, prev_hash, hash, sig FROM audit ORDER BY seq",
    )?;
    let mut rows = stmt.query([])?;
    let mut expected_seq = 1i64;
    let mut prev = GENESIS_PREV.to_vec();
    let mut count = 0u64;
    while let Some(r) = rows.next()? {
        let seq: i64 = r.get(0)?;
        let ts: i64 = r.get(1)?;
        let alg: String = r.get(2)?;
        let event_type: String = r.get(3)?;
        let actor: String = r.get(4)?;
        let payload: String = r.get(5)?;
        let prev_hex: String = r.get(6)?;
        let hash_hex: String = r.get(7)?;
        let sig_hex: String = r.get(8)?;
        if seq != expected_seq {
            return Err(VerifyError::SeqGap {
                expected: expected_seq,
                found: seq,
            });
        }
        if hex::decode(&prev_hex).ok().as_deref() != Some(prev.as_slice()) {
            return Err(VerifyError::BrokenLink { seq });
        }
        let h = entry_hash(seq, ts, &alg, &event_type, &actor, &payload, &prev);
        if hex::decode(&hash_hex).ok().as_deref() != Some(h.as_slice()) {
            return Err(VerifyError::HashMismatch { seq });
        }
        let sig = hex::decode(&sig_hex).unwrap_or_default();
        if alg != verifier.algorithm() || !verifier.verify(&h, &sig) {
            return Err(VerifyError::BadSignature { seq });
        }
        prev = h.to_vec();
        expected_seq += 1;
        count += 1;
    }
    Ok(count)
}
