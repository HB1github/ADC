//! Nachpruefung der Freigaben ab einem Stichtag (ADR-0035, 4.5) durch jemanden, der der VM nicht vertraut.

use super::passkey::{Approvers, PasskeyAssertion};
use super::token::ApprovalToken;
use super::{check_against_chain, ApprovalRequest, Claim, MAX_TTL_SECS};
use crate::audit::sign::Ed25519Verifier;
use crate::audit::verify::verify_chain;
use ed25519_dalek::VerifyingKey;
use serde_json::{json, Value};
use std::path::Path;

/// Spielraum zwischen Pruefzeitpunkt und Zeitstempel des Eintrags (beide aus der VM, nur Plausibilitaet).
const CLOCK_SLACK_SECS: u64 = 60;

/// Prueft den Nachweis eines Eintrags; liefert Nonce und Ablauf.
fn check_proof(
    p: &Value,
    req: &ApprovalRequest,
    approver: &str,
    approvers: &Approvers,
    chain_key: &VerifyingKey,
) -> Result<(String, u64), &'static str> {
    if !p["proof"].is_object() {
        return Err("missing_proof");
    }
    let proof = p["proof"].to_string();
    match p["method"].as_str() {
        Some("token") => {
            let t = ApprovalToken::from_json(&proof).ok_or("missing_proof")?;
            if t.issue_id != req.issue_id || t.diff_hash != req.diff_hash {
                return Err("proof_mismatch");
            }
            if t.approver != approver {
                return Err("wrong_approver");
            }
            let key = approvers.token_key(approver).ok_or("unknown_approver")?;
            if key == chain_key {
                return Err("approver_key_is_agent_key");
            }
            if !t.signature_valid(&Ed25519Verifier::new(*key)) {
                return Err("invalid_signature");
            }
            Ok((t.nonce, t.expires))
        }
        Some("passkey") => {
            let a = PasskeyAssertion::from_json(&proof).ok_or("missing_proof")?;
            if approvers.verify(req, &a)? != approver {
                return Err("wrong_approver");
            }
            Ok((a.nonce, a.expires))
        }
        _ => Err("unknown_method"),
    }
}

/// Bedingungen (a) bis (e) aus ADR-0035 fuer eine `hitl_approved`; `earlier` ist die Kette davor.
fn check_entry(
    p: &Value,
    ts_ms: i64,
    earlier: &[(String, Value)],
    approvers: &Approvers,
    chain_key: &VerifyingKey,
) -> Result<(), &'static str> {
    if p["v"] != 2 {
        return Err("not_v2");
    }
    let text = |k: &str| p[k].as_str().ok_or("malformed_entry");
    let req = ApprovalRequest {
        issue_id: text("issue_id")?,
        diff_hash: text("diff_hash")?,
    };
    let approver = text("approver")?;
    let (nonce, expires) = check_proof(p, &req, approver, approvers, chain_key)?;
    let ts = u64::try_from(ts_ms / 1000).unwrap_or(0);
    if expires.saturating_add(CLOCK_SLACK_SECS) <= ts {
        return Err("expired");
    }
    if expires.saturating_sub(ts) > MAX_TTL_SECS {
        return Err("ttl_too_long");
    }
    let claim = Claim {
        approver,
        method: "",
        nonce: &nonce,
        proof: Value::Null,
    };
    if check_against_chain(earlier, &req, &claim)? != text("author")? {
        return Err("author_mismatch");
    }
    Ok(())
}

fn entries(db: &Path, up_to: u64) -> rusqlite::Result<Vec<(i64, i64, String, Value)>> {
    let conn =
        rusqlite::Connection::open_with_flags(db, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY)?;
    let mut stmt = conn.prepare(
        "SELECT seq, ts, event_type, payload FROM audit
         WHERE event_type IN ('hitl_request', 'hitl_approved', 'hitl_denied') AND seq <= ?1 ORDER BY seq",
    )?;
    let rows = stmt.query_map([up_to as i64], |r| {
        let payload: String = r.get(3)?;
        let payload = serde_json::from_str(&payload).unwrap_or(Value::Null);
        Ok((r.get(0)?, r.get(1)?, r.get(2)?, payload))
    })?;
    rows.collect()
}

fn failed(error: String) -> Value {
    json!({"ok": false, "error": error, "checked": 0, "approved": [], "violations": []})
}

/// Prueft die Kette und jede `hitl_approved` ab Eintrag `from`. Ergebnis:
/// `{ok, error, checked, approved: [gueltige Freigaben], violations: [{seq, issue_id, reason}]}`.
pub fn verify_approvals(
    db: &Path,
    chain_key: &VerifyingKey,
    approvers: &Approvers,
    from: i64,
) -> Value {
    let verified = match verify_chain(db, &Ed25519Verifier::new(*chain_key)) {
        Ok(n) => n,
        Err(e) => return failed(e.to_string()),
    };
    // Nur gepruefte Eintraege: waehrend der Pruefung angehaengte bleiben aussen vor.
    let rows = match entries(db, verified) {
        Ok(r) => r,
        Err(e) => return failed(e.to_string()),
    };
    let history: Vec<(String, Value)> = rows
        .iter()
        .map(|(_, _, e, p)| (e.clone(), p.clone()))
        .collect();
    let (mut checked, mut approved, mut violations) = (0, Vec::<Value>::new(), Vec::new());
    // Gueltige Freigaben, seit denen dieselbe Anfrage nicht neu gestellt wurde.
    let mut standing = Vec::<Value>::new();
    let of_request = |a: &Value, p: &Value| {
        a["issue_id"] == p["issue_id"]
            && (p["diff_hash"].is_null() || a["diff_hash"] == p["diff_hash"])
    };
    for (i, (seq, ts, event, p)) in rows.iter().enumerate() {
        if *seq < from {
            continue;
        }
        let violation = |reason| json!({"seq": seq, "issue_id": p["issue_id"], "reason": reason});
        match event.as_str() {
            "hitl_approved" => {
                checked += 1;
                match check_entry(p, *ts, &history[..i], approvers, chain_key) {
                    Ok(()) => {
                        let a = json!({
                            "seq": seq, "issue_id": p["issue_id"], "diff_hash": p["diff_hash"],
                            "approver": p["approver"], "method": p["method"],
                        });
                        standing.push(a.clone());
                        approved.push(a);
                    }
                    Err(reason) => violations.push(violation(reason)),
                }
            }
            "hitl_request" => standing.retain(|a| !of_request(a, p)),
            // Eine Ablehnung nach der Freigabe widerspricht ihr; die Freigabe gilt dann nicht.
            "hitl_denied" => {
                if let Some(n) = standing.iter().position(|a| of_request(a, p)) {
                    let contradicted = standing.remove(n);
                    approved.retain(|a| *a != contradicted);
                    violations.push(violation("conflicting_decision"));
                }
            }
            _ => {}
        }
    }
    json!({
        "ok": violations.is_empty(), "error": null, "checked": checked,
        "approved": approved, "violations": violations,
    })
}
