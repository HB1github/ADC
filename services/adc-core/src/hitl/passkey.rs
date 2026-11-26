//! Passkey-Weg (ADR-0027, ADR-0035): prueft eine WebAuthn-Assertion (ES256) wie `webauthn.ts`.

use super::{decide, ApprovalRequest, Claim, HitlError, MAX_TTL_SECS};
use crate::audit::sign::AuditSigner;
use crate::audit::AuditLog;
use crate::hitl::token::MAX_FIELD;
use ed25519_dalek::VerifyingKey;
use ring::signature::{UnparsedPublicKey, ECDSA_P256_SHA256_ASN1};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::HashMap;

/// Obergrenze je base64url-Feld; die Felder landen als Nachweis in der Kette.
const MAX_PROOF_FIELD: usize = 4096;
/// DER-Kopf eines SPKI mit P-256-Schluessel; danach folgen 65 Bytes (unkomprimierter Punkt).
const SPKI_PREFIX: &[u8] = &[
    0x30, 0x59, 0x30, 0x13, 0x06, 0x07, 0x2a, 0x86, 0x48, 0xce, 0x3d, 0x02, 0x01, 0x06, 0x08, 0x2a,
    0x86, 0x48, 0xce, 0x3d, 0x03, 0x01, 0x07, 0x03, 0x42, 0x00,
];
const FLAG_UP: u8 = 0x01;
const FLAG_UV: u8 = 0x04;

fn base64url(s: &str) -> Option<Vec<u8>> {
    let (mut out, mut acc, mut bits) = (Vec::new(), 0u32, 0);
    for c in s.trim_end_matches('=').bytes() {
        let v = match c {
            b'A'..=b'Z' => c - b'A',
            b'a'..=b'z' => c - b'a' + 26,
            b'0'..=b'9' => c - b'0' + 52,
            b'-' => 62,
            b'_' => 63,
            _ => return None,
        };
        acc = (acc << 6 | u32::from(v)) & 0xffff;
        bits += 6;
        if bits >= 8 {
            bits -= 8;
            out.push((acc >> bits) as u8);
        }
    }
    Some(out)
}

/// SHA-256 ueber die kanonische Freigabe, bytegleich zu `JSON.stringify` in `webauthn.ts`.
fn challenge_digest(issue_id: &str, diff_hash: &str, expires: u64, nonce: &str) -> Vec<u8> {
    let text = |s: &str| Value::from(s).to_string();
    let canon = format!(
        r#"{{"v":1,"issue_id":{},"diff_hash":{},"expires":{expires},"nonce":{}}}"#,
        text(issue_id),
        text(diff_hash),
        text(nonce)
    );
    Sha256::digest(canon.as_bytes()).to_vec()
}

/// Die Challenge in base64url, wie der Browser sie signiert.
pub fn challenge_for(issue_id: &str, diff_hash: &str, expires: u64, nonce: &str) -> String {
    const ABC: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    let digest = challenge_digest(issue_id, diff_hash, expires, nonce);
    let mut out = String::new();
    for chunk in digest.chunks(3) {
        let n = (0..3).fold(0u32, |n, i| n << 8 | u32::from(*chunk.get(i).unwrap_or(&0)));
        out.extend((0..=chunk.len()).map(|i| ABC[(n >> (18 - 6 * i) & 63) as usize] as char));
    }
    out
}

/// Assertion samt Nonce und Ablauf; zugleich der Nachweis im Audit-Eintrag.
#[derive(Debug, Clone)]
pub struct PasskeyAssertion {
    pub credential_id: String,
    pub authenticator_data: String,
    pub client_data_json: String,
    pub signature: String,
    pub nonce: String,
    pub expires: u64,
}

impl PasskeyAssertion {
    pub fn from_json(s: &str) -> Option<Self> {
        let v: Value = serde_json::from_str(s).ok()?;
        let text = |k: &str| v[k].as_str().map(str::to_owned);
        Some(Self {
            credential_id: text("credential_id")?,
            authenticator_data: text("authenticator_data")?,
            client_data_json: text("client_data_json")?,
            signature: text("signature")?,
            nonce: text("nonce")?,
            expires: v["expires"].as_u64()?,
        })
    }

    pub fn to_json(&self) -> Value {
        json!({
            "credential_id": self.credential_id, "authenticator_data": self.authenticator_data,
            "client_data_json": self.client_data_json, "signature": self.signature,
            "nonce": self.nonce, "expires": self.expires,
        })
    }

    fn well_formed(&self) -> bool {
        let short = [&self.credential_id, &self.nonce];
        let long = [
            &self.authenticator_data,
            &self.client_data_json,
            &self.signature,
        ];
        short
            .iter()
            .all(|f| !f.is_empty() && f.len() <= MAX_PROOF_FIELD)
            && long.iter().all(|f| f.len() <= MAX_PROOF_FIELD)
            && self.nonce.len() <= MAX_FIELD
    }
}

/// Hinterlegte Freigeber aus `approvers.json`.
pub struct Approvers {
    rp_id: String,
    origin: String,
    /// `credential_id` -> (Freigeber, Public Key als SPKI in base64url).
    passkeys: HashMap<String, (String, String)>,
    /// Freigeber -> Ed25519-Public-Key fuer den Token-Weg.
    token_keys: HashMap<String, VerifyingKey>,
}

impl Approvers {
    /// `None` bei unvollstaendiger Datei, ungueltigem Ed25519-Key oder doppelt vergebener `credential_id`.
    pub fn from_json(s: &str) -> Option<Self> {
        let v: Value = serde_json::from_str(s).ok()?;
        let (mut passkeys, mut token_keys) = (HashMap::new(), HashMap::new());
        for (name, entry) in v["approvers"].as_object()? {
            if let Some(h) = entry.get("ed25519") {
                let bytes: [u8; 32] = hex::decode(h.as_str()?).ok()?.try_into().ok()?;
                token_keys.insert(name.clone(), VerifyingKey::from_bytes(&bytes).ok()?);
            }
            for k in entry["passkeys"].as_array().into_iter().flatten() {
                let id = k["credential_id"].as_str()?.to_owned();
                let key = (name.clone(), k["spki"].as_str()?.to_owned());
                if passkeys.insert(id, key).is_some() {
                    return None;
                }
            }
        }
        Some(Self {
            rp_id: v["rp_id"].as_str()?.to_owned(),
            origin: v["origin"].as_str()?.to_owned(),
            passkeys,
            token_keys,
        })
    }

    pub(super) fn token_key(&self, approver: &str) -> Option<&VerifyingKey> {
        self.token_keys.get(approver)
    }

    fn name_of(&self, credential_id: &str) -> Option<&str> {
        self.passkeys.get(credential_id).map(|(n, _)| n.as_str())
    }

    /// Prueft die Signatur zu genau dieser Anfrage (ohne Ablauf und Kette); liefert den Freigeber.
    pub fn verify(
        &self,
        req: &ApprovalRequest,
        a: &PasskeyAssertion,
    ) -> Result<&str, &'static str> {
        if !a.well_formed() || req.diff_hash.is_empty() {
            return Err("malformed_assertion");
        }
        let (name, spki) = self
            .passkeys
            .get(&a.credential_id)
            .ok_or("wrong_credential")?;
        let client_data = base64url(&a.client_data_json).ok_or("client_data_malformed")?;
        let cd: Value =
            serde_json::from_slice(&client_data).map_err(|_| "client_data_malformed")?;
        if cd["type"] != "webauthn.get" {
            return Err("wrong_type");
        }
        let challenge = cd["challenge"].as_str().and_then(base64url);
        if challenge
            != Some(challenge_digest(
                req.issue_id,
                req.diff_hash,
                a.expires,
                &a.nonce,
            ))
        {
            return Err("challenge_mismatch");
        }
        if cd["origin"] != self.origin.as_str() {
            return Err("origin_mismatch");
        }
        if cd["crossOrigin"] == true {
            return Err("cross_origin");
        }
        let mut signed = base64url(&a.authenticator_data)
            .filter(|d| d.len() >= 37)
            .ok_or("authdata_malformed")?;
        if signed[..32] != Sha256::digest(self.rp_id.as_bytes())[..] {
            return Err("rpid_mismatch");
        }
        if signed[32] & FLAG_UP == 0 {
            return Err("user_not_present");
        }
        if signed[32] & FLAG_UV == 0 {
            return Err("user_not_verified");
        }
        let der = base64url(spki).ok_or("public_key_invalid")?;
        let point = der
            .strip_prefix(SPKI_PREFIX)
            .filter(|p| p.len() == 65 && p[0] == 0x04)
            .ok_or("key_not_es256")?;
        let signature = base64url(&a.signature).ok_or("invalid_signature")?;
        signed.extend_from_slice(&Sha256::digest(&client_data));
        UnparsedPublicKey::new(&ECDSA_P256_SHA256_ASN1, point)
            .verify(&signed, &signature)
            .map_err(|_| "invalid_signature")?;
        Ok(name)
    }
}

/// Wie `authorize`, aber mit Passkey: der Freigeber folgt aus der `credential_id`, nicht vom Aufrufer.
pub fn authorize_passkey(
    log: &AuditLog,
    signer: &dyn AuditSigner,
    approvers: &Approvers,
    req: &ApprovalRequest,
    a: &PasskeyAssertion,
    now: u64,
) -> Result<(), HitlError> {
    let verdict = approvers.verify(req, a).and_then(|_| {
        if a.expires <= now {
            return Err("expired");
        }
        if a.expires - now > MAX_TTL_SECS {
            return Err("ttl_too_long");
        }
        Ok(())
    });
    let claim = Claim {
        approver: approvers.name_of(&a.credential_id).unwrap_or("unknown"),
        method: "passkey",
        nonce: &a.nonce,
        proof: a.to_json(),
    };
    decide(log, signer, req, claim, verdict)
}
