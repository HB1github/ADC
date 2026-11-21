use super::chain::GENESIS_PREV;
use super::sign::{AuditSigner, AuditVerifier};
use rusqlite::{Connection, OpenFlags};
use sha2::{Digest, Sha256};
use std::fmt;
use std::path::Path;

fn anchor_msg(n: i64, head: &[u8], ts: i64, alg: &str) -> [u8; 32] {
    let mut h = Sha256::new();
    for f in [
        b"adc-anchor-v1".as_slice(),
        &n.to_be_bytes(),
        head,
        &ts.to_be_bytes(),
        alg.as_bytes(),
    ] {
        h.update((f.len() as u64).to_be_bytes());
        h.update(f);
    }
    h.finalize().into()
}

#[derive(Debug)]
pub enum AnchorError {
    Io(String),
    EmptyChain,
    Malformed { line: usize },
    BadSignature { line: usize },
    Truncated { anchor_n: i64, chain_len: i64 },
    HeadMismatch { anchor_n: i64 },
}

impl fmt::Display for AnchorError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Io(e) => write!(f, "anchor error: {e}"),
            Self::EmptyChain => write!(f, "cannot anchor an empty chain"),
            Self::Malformed { line } => write!(f, "malformed anchor at line {line}"),
            Self::BadSignature { line } => write!(f, "bad anchor signature at line {line}"),
            Self::Truncated {
                anchor_n,
                chain_len,
            } => write!(
                f,
                "chain truncated: anchor covers {anchor_n} entries, chain has {chain_len}"
            ),
            Self::HeadMismatch { anchor_n } => {
                write!(
                    f,
                    "entry {anchor_n} does not match anchor hash (chain replaced)"
                )
            }
        }
    }
}

impl From<rusqlite::Error> for AnchorError {
    fn from(e: rusqlite::Error) -> Self {
        Self::Io(e.to_string())
    }
}

fn open_ro(db: &Path) -> Result<Connection, AnchorError> {
    Ok(Connection::open_with_flags(
        db,
        OpenFlags::SQLITE_OPEN_READ_ONLY,
    )?)
}

/// Erzeugt eine signierte Anker-Zeile (JSON) fuer den aktuellen Kettenkopf.
pub fn make_anchor(db: &Path, signer: &dyn AuditSigner, ts_ms: i64) -> Result<String, AnchorError> {
    let conn = open_ro(db)?;
    let (n, head): (i64, String) = conn
        .query_row(
            "SELECT seq, hash FROM audit ORDER BY seq DESC LIMIT 1",
            [],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )
        .map_err(|_| AnchorError::EmptyChain)?;
    let head_bytes = hex::decode(&head).map_err(|e| AnchorError::Io(e.to_string()))?;
    let alg = signer.algorithm();
    let sig = signer.sign(&anchor_msg(n, &head_bytes, ts_ms, alg));
    Ok(serde_json::json!({
        "v": 1, "n": n, "head": head, "ts": ts_ms, "alg": alg, "sig": hex::encode(sig)
    })
    .to_string())
}

/// Prueft alle Anker: Signatur, Kette mindestens bis n, Hash von Eintrag n == Anker-Kopf.
/// Setzt voraus, dass die Kette selbst bereits per `verify_chain` geprueft wurde.
pub fn verify_anchors(
    db: &Path,
    anchors_file: &Path,
    verifier: &dyn AuditVerifier,
) -> Result<usize, AnchorError> {
    let text = std::fs::read_to_string(anchors_file).map_err(|e| AnchorError::Io(e.to_string()))?;
    let conn = open_ro(db)?;
    let chain_len: i64 =
        conn.query_row("SELECT COALESCE(MAX(seq),0) FROM audit", [], |r| r.get(0))?;
    let mut count = 0;
    for (i, l) in text
        .lines()
        .enumerate()
        .filter(|(_, l)| !l.trim().is_empty())
    {
        let line = i + 1;
        let bad = || AnchorError::Malformed { line };
        let v: serde_json::Value = serde_json::from_str(l).map_err(|_| bad())?;
        let n = v["n"].as_i64().ok_or_else(bad)?;
        let head = v["head"].as_str().ok_or_else(bad)?;
        let ts = v["ts"].as_i64().ok_or_else(bad)?;
        let alg = v["alg"].as_str().ok_or_else(bad)?;
        let sig = hex::decode(v["sig"].as_str().ok_or_else(bad)?).map_err(|_| bad())?;
        let head_bytes = hex::decode(head).map_err(|_| bad())?;
        if alg != verifier.algorithm()
            || !verifier.verify(&anchor_msg(n, &head_bytes, ts, alg), &sig)
        {
            return Err(AnchorError::BadSignature { line });
        }
        if n < 1 || head_bytes == GENESIS_PREV {
            return Err(bad());
        }
        if chain_len < n {
            return Err(AnchorError::Truncated {
                anchor_n: n,
                chain_len,
            });
        }
        let h: Option<String> = conn
            .query_row("SELECT hash FROM audit WHERE seq=?1", [n], |r| r.get(0))
            .ok();
        if h.as_deref() != Some(head) {
            return Err(AnchorError::HeadMismatch { anchor_n: n });
        }
        count += 1;
    }
    Ok(count)
}
