//! Freigabe-Anfragen v2 (ADR-0035): der Hash deckt alle Felder ab; der Zustand je Anfrage kommt aus der Kette.

use super::HitlError;
use crate::audit::sign::AuditSigner;
use crate::audit::{AuditLog, NewEntry};
use rusqlite::Connection;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};

#[derive(Debug, Clone, Copy)]
pub struct NewRequest<'a> {
    pub id: &'a str,
    pub author: &'a str,
    pub action: &'a str,
    pub class: &'a str,
    pub tier: &'a str,
    pub policy: &'a str,
    pub risk: &'a str,
    /// Leer, wenn die Anfrage keinen Kontext hat.
    pub context_sha256: &'a str,
}

/// SHA-256 ueber laengenpraefixierte Felder (wie `audit/chain.rs`), Form `sha256:<hex>`.
pub fn request_hash(r: &NewRequest) -> String {
    let mut h = Sha256::new();
    for field in [
        "adc-hitl-request-v2",
        r.id,
        r.author,
        r.action,
        r.class,
        r.tier,
        r.policy,
        r.risk,
        r.context_sha256,
    ] {
        h.update((field.len() as u64).to_be_bytes());
        h.update(field.as_bytes());
    }
    format!("sha256:{}", hex::encode(h.finalize()))
}

/// Alle Anfragen und Entscheidungen in Kettenreihenfolge.
pub(super) fn history(conn: &Connection) -> rusqlite::Result<Vec<(String, Value)>> {
    let mut stmt = conn.prepare(
        "SELECT event_type, payload FROM audit
         WHERE event_type IN ('hitl_request', 'hitl_approved', 'hitl_denied') ORDER BY seq",
    )?;
    let rows = stmt.query_map([], |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)))?;
    rows.map(|r| r.map(|(e, p)| (e, serde_json::from_str(&p).unwrap_or(Value::Null))))
        .collect()
}

pub(super) enum State<'a> {
    Unknown,
    Open(&'a Value),
    Decided,
}

/// Zustand der Anfrage `(id, hash)`: eine neue Anfrage oeffnet, `approved`/`denied` schliesst.
/// Ablehnungen ohne `diff_hash` (Altbestand) schliessen alles unter der ID.
pub(super) fn state<'a>(history: &'a [(String, Value)], id: &str, hash: &str) -> State<'a> {
    let mut state = State::Unknown;
    for (event, p) in history.iter().filter(|(_, p)| p["issue_id"] == id) {
        let same = p["diff_hash"] == hash;
        match event.as_str() {
            "hitl_request" if same => state = State::Open(p),
            _ if event != "hitl_request" && (same || p["diff_hash"].is_null()) => {
                if matches!(state, State::Open(_)) {
                    state = State::Decided;
                }
            }
            _ => {}
        }
    }
    state
}

/// Prueft, dass die gespeicherten Felder zum Hash passen; liefert den Autor aus der Kette.
pub(super) fn checked_author<'a>(p: &'a Value, hash: &str) -> Result<&'a str, &'static str> {
    if p["v"] != 2 {
        return Err("unsupported_request_version");
    }
    let text = |k: &str| p[k].as_str().ok_or("request_hash_mismatch");
    let request = NewRequest {
        id: text("issue_id")?,
        author: text("author")?,
        action: text("action")?,
        class: text("class")?,
        tier: text("tier")?,
        policy: text("policy")?,
        risk: text("risk")?,
        context_sha256: p["context_sha256"].as_str().unwrap_or(""),
    };
    if request_hash(&request) != hash {
        return Err("request_hash_mismatch");
    }
    Ok(request.author)
}

/// Schreibt `hitl_request`; je ID ist hoechstens eine Anfrage offen. Liefert den `diff_hash`.
pub fn file_request(
    log: &AuditLog,
    signer: &dyn AuditSigner,
    r: &NewRequest,
) -> Result<String, HitlError> {
    let hash = request_hash(r);
    log.append_with(signer, |conn| {
        let history = history(conn)?;
        let open = history
            .iter()
            .filter(|(e, p)| e == "hitl_request" && p["issue_id"] == r.id)
            .filter_map(|(_, p)| p["diff_hash"].as_str())
            .any(|h| matches!(state(&history, r.id, h), State::Open(_)));
        if open {
            return Err(HitlError::Rejected("request_already_open"));
        }
        let context = Some(r.context_sha256).filter(|c| !c.is_empty());
        Ok(NewEntry {
            event_type: "hitl_request".into(),
            actor: r.author.into(),
            payload: json!({
                "v": 2, "issue_id": r.id, "diff_hash": hash, "author": r.author, "action": r.action,
                "class": r.class, "tier": r.tier, "policy": r.policy, "risk": r.risk,
                "context_sha256": context,
            })
            .to_string(),
        })
    })?;
    Ok(hash)
}
