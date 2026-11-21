use ed25519_dalek::{Signature, Signer, SigningKey, VerifyingKey};

/// Signaturschnittstelle des Audit-Logs. Ed25519 ist implementiert;
/// ML-DSA (PQC) wird spaeter als weitere Implementierung ergaenzt (SECURITY/crypto-notes.md).
pub trait AuditSigner {
    fn algorithm(&self) -> &'static str;
    fn sign(&self, msg: &[u8]) -> Vec<u8>;
}

pub trait AuditVerifier {
    fn algorithm(&self) -> &'static str;
    fn verify(&self, msg: &[u8], sig: &[u8]) -> bool;
}

pub struct Ed25519Signer(SigningKey);

impl Ed25519Signer {
    pub fn new(key: SigningKey) -> Self {
        Self(key)
    }
}

impl AuditSigner for Ed25519Signer {
    fn algorithm(&self) -> &'static str {
        "ed25519"
    }
    fn sign(&self, msg: &[u8]) -> Vec<u8> {
        self.0.sign(msg).to_bytes().to_vec()
    }
}

pub struct Ed25519Verifier(VerifyingKey);

impl Ed25519Verifier {
    pub fn new(key: VerifyingKey) -> Self {
        Self(key)
    }

    pub fn from_hex(s: &str) -> Option<Self> {
        let bytes: [u8; 32] = hex::decode(s.trim()).ok()?.try_into().ok()?;
        VerifyingKey::from_bytes(&bytes).ok().map(Self)
    }
}

impl AuditVerifier for Ed25519Verifier {
    fn algorithm(&self) -> &'static str {
        "ed25519"
    }
    fn verify(&self, msg: &[u8], sig: &[u8]) -> bool {
        let Ok(bytes) = <[u8; 64]>::try_from(sig) else {
            return false;
        };
        self.0
            .verify_strict(msg, &Signature::from_bytes(&bytes))
            .is_ok()
    }
}
