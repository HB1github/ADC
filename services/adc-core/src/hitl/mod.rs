pub mod passkey;
pub mod request;
pub mod token;
pub mod verify;

use crate::audit::sign::{AuditSigner, Ed25519Verifier};
use crate::audit::{AuditLog, NewEntry};
use ed25519_dalek::VerifyingKey;
use serde_json::{json, Value};
use token::{ApprovalToken, MAX_FIELD};

/// Laengste zulaessige Gueltigkeit eines Tokens ab Pruefzeitpunkt.
pub const MAX_TTL_SECS: u64 = 7 * 24 * 3600;

/// Zu genehmigender Zustandswechsel `Awaiting HITL -> Approved`.
pub struct ApprovalRequest<'a> {
    pub issue_id: &'a str,
    pub diff_hash: &'a str,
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

impl From<rusqlite::Error> for HitlError {
    fn from(e: rusqlite::Error) -> Self {
        Self::Db(e)
    }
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

/// Was ein Freigabeweg nach seiner eigenen Pruefung behauptet.
struct Claim<'a> {
    approver: &'a str,
    method: &'static str,
    nonce: &'a str,
    proof: Value,
}

/// Pruefungen, die den Stand der Kette brauchen; liefert den Autor aus der Anfrage.
fn check_against_chain<'a>(
    history: &'a [(String, Value)],
    req: &ApprovalRequest,
    claim: &Claim,
) -> Result<&'a str, &'static str> {
    let used = history.iter().any(|(event, p)| {
        event == "hitl_approved"
            && (p["proof"]["nonce"] == claim.nonce || p["nonce"] == claim.nonce)
    });
    if used {
        return Err("replay");
    }
    let stored = match request::state(history, req.issue_id, req.diff_hash) {
        request::State::Unknown => return Err("unknown_request"),
        request::State::Decided => return Err("already_decided"),
        request::State::Open(p) => p,
    };
    let author = request::checked_author(stored, req.diff_hash)?;
    // ADR-0035 E4: nur das Fortsetzen darf selbst angefragt und freigegeben werden.
    let own_resume = req.issue_id.starts_with("control:resume:");
    if claim.approver.starts_with("agent:") || (claim.approver == author && !own_resume) {
        return Err("self_approval");
    }
    Ok(author)
}

/// Schreibt je Entscheidung einen signierten Audit-Eintrag (`hitl_approved` mit Nachweis /
/// `hitl_rejected`). Anfrage, Autor und benutzte Nonces kommen aus der Kette, in derselben
/// Schreibtransaktion wie der neue Eintrag. Audit-Fehler = Ablehnung.
fn decide(
    log: &AuditLog,
    signer: &dyn AuditSigner,
    req: &ApprovalRequest,
    claim: Claim,
    mut verdict: Result<(), &'static str>,
) -> Result<(), HitlError> {
    log.append_with(signer, |conn| {
        let history = request::history(conn)?;
        let mut author = None;
        if verdict.is_ok() {
            match check_against_chain(&history, req, &claim) {
                Ok(a) => author = Some(a.to_owned()),
                Err(reason) => verdict = Err(reason),
            }
        }
        let payload = match &author {
            Some(author) => json!({
                "v": 2, "issue_id": req.issue_id, "diff_hash": req.diff_hash, "author": author,
                "approver": claim.approver, "method": claim.method, "proof": claim.proof,
                "decision": "approved", "reason": null, "transition": "Awaiting HITL -> Approved",
            }),
            None => json!({
                "v": 2, "issue_id": req.issue_id, "diff_hash": req.diff_hash,
                "approver": claim.approver, "method": claim.method,
                "decision": "rejected", "reason": verdict.err(), "transition": "Awaiting HITL -> Approved",
            }),
        };
        Ok::<_, rusqlite::Error>(NewEntry {
            event_type: if author.is_some() { "hitl_approved" } else { "hitl_rejected" }.into(),
            actor: claim.approver.to_owned(),
            payload: payload.to_string(),
        })
    })?;
    verdict.map_err(HitlError::Rejected)
}

/// Token-Weg: prueft das Token fail-closed; Anfrage und Kette prueft `decide`.
pub fn authorize(
    log: &AuditLog,
    signer: &dyn AuditSigner,
    policy: &ApprovalPolicy,
    req: &ApprovalRequest,
    token: &ApprovalToken,
    now: u64,
) -> Result<(), HitlError> {
    let claim = Claim {
        approver: &token.approver,
        method: "token",
        nonce: &token.nonce,
        proof: serde_json::from_str(&token.to_json()).unwrap_or(Value::Null),
    };
    let verdict = check(policy, req, token, now);
    decide(log, signer, req, claim, verdict)
}
