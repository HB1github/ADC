pub mod anchor;
pub mod chain;
pub mod sign;
pub mod verify;

use rusqlite::{Connection, TransactionBehavior};
use sign::AuditSigner;
use std::path::Path;
use std::time::{SystemTime, UNIX_EPOCH};

const SCHEMA: &str = "
CREATE TABLE IF NOT EXISTS audit (
  seq INTEGER PRIMARY KEY,
  ts INTEGER NOT NULL,
  alg TEXT NOT NULL,
  event_type TEXT NOT NULL,
  actor TEXT NOT NULL,
  payload TEXT NOT NULL,
  prev_hash TEXT NOT NULL,
  hash TEXT NOT NULL,
  sig TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
";

pub struct NewEntry {
    pub event_type: String,
    pub actor: String,
    pub payload: String,
}

pub struct AuditLog {
    conn: Connection,
}

impl AuditLog {
    pub fn open(path: &Path) -> rusqlite::Result<Self> {
        let conn = Connection::open(path)?;
        conn.pragma_update(None, "journal_mode", "WAL")?;
        conn.execute_batch(SCHEMA)?;
        Ok(Self { conn })
    }

    /// Haengt einen signierten Eintrag an die Hash-Kette an und liefert die Sequenznummer.
    pub fn append(
        &self,
        signer: &dyn AuditSigner,
        event_type: &str,
        actor: &str,
        payload: &str,
    ) -> rusqlite::Result<i64> {
        self.append_with(signer, |_| {
            Ok::<_, rusqlite::Error>(NewEntry {
                event_type: event_type.to_owned(),
                actor: actor.to_owned(),
                payload: payload.to_owned(),
            })
        })
    }

    /// Wie `append`, aber `decide` liest die Kette in derselben Schreibtransaktion und bestimmt daraus den
    /// Eintrag: zwischen Pruefung und Eintrag kann niemand anderes anhaengen. `Err` = kein Eintrag.
    pub fn append_with<E: From<rusqlite::Error>>(
        &self,
        signer: &dyn AuditSigner,
        decide: impl FnOnce(&Connection) -> Result<NewEntry, E>,
    ) -> Result<i64, E> {
        let tx = rusqlite::Transaction::new_unchecked(&self.conn, TransactionBehavior::Immediate)?;
        let entry = decide(&tx)?;
        let (event_type, actor, payload) = (&entry.event_type, &entry.actor, &entry.payload);
        let last: Option<(i64, String)> = tx
            .query_row(
                "SELECT seq, hash FROM audit ORDER BY seq DESC LIMIT 1",
                [],
                |r| Ok((r.get(0)?, r.get(1)?)),
            )
            .ok();
        let (seq, prev) = match last {
            Some((s, h)) => (s + 1, hex::decode(h).expect("stored hash is hex")),
            None => (1, chain::GENESIS_PREV.to_vec()),
        };
        let ts = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_millis() as i64)
            .unwrap_or(0);
        let alg = signer.algorithm();
        let hash = chain::entry_hash(seq, ts, alg, event_type, actor, payload, &prev);
        let sig = signer.sign(&hash);
        tx.execute(
            "INSERT INTO audit (seq, ts, alg, event_type, actor, payload, prev_hash, hash, sig)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)",
            rusqlite::params![
                seq,
                ts,
                alg,
                event_type,
                actor,
                payload,
                hex::encode(prev),
                hex::encode(hash),
                hex::encode(sig)
            ],
        )?;
        tx.commit()?;
        Ok(seq)
    }
}
