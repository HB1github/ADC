//! Software-Authenticator fuer die Passkey-Tests.
#![allow(dead_code)]

use adc_core::hitl::passkey::{challenge_for, PasskeyAssertion};
use ring::rand::SystemRandom;
use ring::signature::{EcdsaKeyPair, KeyPair, ECDSA_P256_SHA256_ASN1_SIGNING};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};

pub const RP: &str = "localhost";
pub const ORIGIN: &str = "http://localhost:3100";
/// DER-Kopf eines SPKI mit unkomprimiertem P-256-Punkt (danach 65 Bytes).
const SPKI_PREFIX: &str = "3059301306072a8648ce3d020106082a8648ce3d030107034200";

pub fn b64(bytes: &[u8]) -> String {
    const ABC: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    let mut out = String::new();
    for chunk in bytes.chunks(3) {
        let mut n = 0u32;
        for i in 0..3 {
            n = n << 8 | u32::from(*chunk.get(i).unwrap_or(&0));
        }
        for i in 0..=chunk.len() {
            out.push(ABC[(n >> (18 - 6 * i) & 63) as usize] as char);
        }
    }
    out
}

pub struct Authenticator {
    key: EcdsaKeyPair,
    rng: SystemRandom,
}

impl Authenticator {
    pub fn new() -> Self {
        let rng = SystemRandom::new();
        let alg = &ECDSA_P256_SHA256_ASN1_SIGNING;
        let pkcs8 = EcdsaKeyPair::generate_pkcs8(alg, &rng).unwrap();
        let key = EcdsaKeyPair::from_pkcs8(alg, pkcs8.as_ref(), &rng).unwrap();
        Self { key, rng }
    }

    pub fn spki(&self) -> String {
        let mut der = hex::decode(SPKI_PREFIX).unwrap();
        der.extend_from_slice(self.key.public_key().as_ref());
        b64(&der)
    }

    pub fn sign(&self, d: &Draft) -> PasskeyAssertion {
        let client_data = json!({
            "type": d.kind, "challenge": d.challenge, "origin": d.origin, "crossOrigin": d.cross_origin,
        })
        .to_string();
        let mut auth_data = Sha256::digest(d.rp.as_bytes()).to_vec();
        auth_data.push(d.flags);
        auth_data.extend_from_slice(&7u32.to_be_bytes());
        let mut signed = auth_data.clone();
        signed.extend_from_slice(&Sha256::digest(client_data.as_bytes()));
        let sig = self.key.sign(&self.rng, &signed).unwrap();
        parse(&json!({
            "credential_id": "cred-1", "authenticator_data": b64(&auth_data),
            "client_data_json": b64(client_data.as_bytes()), "signature": b64(sig.as_ref()),
            "nonce": d.nonce, "expires": d.expires,
        }))
    }
}

/// Inhalt einer Assertion; Tests weichen in einzelnen Feldern ab.
#[derive(Clone)]
pub struct Draft {
    pub kind: &'static str,
    pub challenge: String,
    pub origin: &'static str,
    pub cross_origin: bool,
    pub rp: &'static str,
    pub flags: u8,
    pub nonce: String,
    pub expires: u64,
}

pub fn draft(id: &str, hash: &str, nonce: &str, expires: u64) -> Draft {
    Draft {
        kind: "webauthn.get",
        challenge: challenge_for(id, hash, expires, nonce),
        origin: ORIGIN,
        cross_origin: false,
        rp: RP,
        flags: 0x05,
        nonce: nonce.into(),
        expires,
    }
}

pub fn parse(v: &Value) -> PasskeyAssertion {
    PasskeyAssertion::from_json(&v.to_string()).unwrap()
}

pub fn approvers_json(approver: &str, spki: &str) -> String {
    json!({
        "rp_id": RP, "origin": ORIGIN,
        "approvers": { approver: { "passkeys": [{ "credential_id": "cred-1", "spki": spki }] } },
    })
    .to_string()
}
