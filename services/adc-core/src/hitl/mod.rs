pub mod token;

use crate::audit::sign::{AuditSigner, Ed25519Verifier};
use crate::audit::AuditLog;
use ed25519_dalek::VerifyingKey;
use rusqlite::Connection;
use serde_json::json;
use std::path::Path;
use token::{ApprovalToken, MAX_FIELD};

/// Laengste zulaessige Gueltigkeit eines Tokens ab Pruefzeitpunkt.
pub const MAX_TTL_SECS: u64 = 7 * 24 * 3600;

/// Zu genehmigender Zustandswechsel `Awaiting HITL -> Approved`.
pub struct ApprovalRequest<'a> {
    pub issue_id: &'a str,
    pub diff_hash: &'a str,
    /// Autor/Einreicher (Agent oder Mensch); darf nicht selbst freigeben.
    pub author: &'a str,
}

pub struct ApprovalPolicy<'a> {
    pub approver_id: &'a str,
    pub approver_key: &'a VerifyingKey,
    /// Schluessel von Agenten/Dienst (z. B. Audit-Signierschluessel); duerfen nie Approver sein.
    pub agent_keys: &'a [VerifyingKey],
}

#[derive(Debug)]
pub enum HitlError {
    Rejected(&'static str),
    Db(rusqlite::Error),
}

fn check(
    policy: &ApprovalPolicy,
    req: &ApprovalRequest,
    t: &ApprovalToken,
    now: u64,
) -> Result<(), &'static str> {
    let fields = [&t.issue_id, &t.diff_hash, &t.approver, &t.nonce];
    if fields.iter().any(|f| f.is_empty() || f.len() > MAX_FIELD) || req.diff_hash.is_empty() {
        return Err("malformed_token");
    }
    if policy.agent_keys.contains(policy.approver_key) {
        return Err("approver_key_is_agent_key");
    }
    if !t.signature_valid(&Ed25519Verifier::new(*policy.approver_key)) {
        return Err("invalid_signature");
    }
    if t.approver != policy.approver_id {
        return Err("wrong_approver");
    }
    if t.approver.starts_with("agent:") || t.approver == req.author {
        return Err("self_approval");
    }
    if t.issue_id != req.issue_id {
        return Err("wrong_issue");
    }
    if t.diff_hash != req.diff_hash {
        return Err("diff_hash_mismatch");
    }
    if t.expires <= now {
        return Err("expired");
    }
    if t.expires - now > MAX_TTL_SECS {
        return Err("ttl_too_long");
    }
    Ok(())
}

fn consume_nonce(db: &Path, t: &ApprovalToken, now: u64) -> Result<bool, rusqlite::Error> {
    let conn = Connection::open(db)?;
    conn.execute_batch(
        "CREATE TABLE IF NOT EXISTS hitl_nonce (nonce TEXT PRIMARY KEY, issue_id TEXT NOT NULL, used_at INTEGER NOT NULL);",
    )?;
    let n = conn.execute(
        "INSERT OR IGNORE INTO hitl_nonce (nonce, issue_id, used_at) VALUES (?1, ?2, ?3)",
        rusqlite::params![t.nonce, t.issue_id, now as i64],
    )?;
    Ok(n == 1)
}

/// Prueft das Token fail-closed, verbraucht die Nonce (Einmaligkeit) und schreibt je Entscheidung
/// einen signierten Audit-Eintrag (`hitl_approved` / `hitl_rejected`). Audit-Fehler = Ablehnung.
pub fn authorize(
    db: &Path,
    log: &AuditLog,
    signer: &dyn AuditSigner,
    policy: &ApprovalPolicy,
    req: &ApprovalRequest,
    token: &ApprovalToken,
    now: u64,
) -> Result<(), HitlError> {
    let mut verdict = check(policy, req, token, now);
    if verdict.is_ok() && !consume_nonce(db, token, now).map_err(HitlError::Db)? {
        verdict = Err("replay");
    }
    let payload = json!({
        "issue_id": req.issue_id, "diff_hash": req.diff_hash, "author": req.author,
        "approver": token.approver, "nonce": token.nonce,
        "decision": if verdict.is_ok() { "approved" } else { "rejected" },
        "reason": verdict.err(), "transition": "Awaiting HITL -> Approved",
    });
    let (event, actor) = match verdict {
        Ok(()) => ("hitl_approved", token.approver.as_str()),
        Err(_) => ("hitl_rejected", req.author),
    };
    log.append(signer, event, actor, &payload.to_string())
        .map_err(HitlError::Db)?;
    verdict.map_err(HitlError::Rejected)
}
