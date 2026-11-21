use crate::audit::sign::{AuditSigner, AuditVerifier, Ed25519Verifier};
use serde_json::{json, Value};

pub const MAX_FIELD: usize = 256;

/// Signierte Freigabe des Approvers (SECURITY/research 06 §7.4): bindet Issue, Diff-Hash,
/// Approver, Nonce und Ablauf (Unix-Sekunden).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ApprovalToken {
    pub issue_id: String,
    pub diff_hash: String,
    pub approver: String,
    pub nonce: String,
    pub expires: u64,
    pub sig: Vec<u8>,
}

fn field(out: &mut Vec<u8>, bytes: &[u8]) {
    out.extend_from_slice(&(bytes.len() as u64).to_be_bytes());
    out.extend_from_slice(bytes);
}

impl ApprovalToken {
    /// Eindeutige, laengenpraefixierte Kodierung der signierten Felder.
    pub fn message(
        issue_id: &str,
        diff_hash: &str,
        approver: &str,
        nonce: &str,
        expires: u64,
    ) -> Vec<u8> {
        let mut m = Vec::new();
        field(&mut m, b"adc-hitl-v1");
        field(&mut m, issue_id.as_bytes());
        field(&mut m, diff_hash.as_bytes());
        field(&mut m, approver.as_bytes());
        field(&mut m, nonce.as_bytes());
        field(&mut m, &expires.to_be_bytes());
        m
    }

    pub fn sign(
        signer: &dyn AuditSigner,
        issue_id: &str,
        diff_hash: &str,
        approver: &str,
        nonce: &str,
        expires: u64,
    ) -> Self {
        let msg = Self::message(issue_id, diff_hash, approver, nonce, expires);
        Self {
            issue_id: issue_id.into(),
            diff_hash: diff_hash.into(),
            approver: approver.into(),
            nonce: nonce.into(),
            expires,
            sig: signer.sign(&msg),
        }
    }

    pub fn signature_valid(&self, verifier: &Ed25519Verifier) -> bool {
        let msg = Self::message(
            &self.issue_id,
            &self.diff_hash,
            &self.approver,
            &self.nonce,
            self.expires,
        );
        verifier.verify(&msg, &self.sig)
    }

    pub fn to_json(&self) -> String {
        json!({
            "v": 1, "issue_id": self.issue_id, "diff_hash": self.diff_hash,
            "approver": self.approver, "nonce": self.nonce, "expires": self.expires,
            "sig": hex::encode(&self.sig),
        })
        .to_string()
    }

    pub fn from_json(s: &str) -> Option<Self> {
        let v: Value = serde_json::from_str(s).ok()?;
        if v["v"] != 1 {
            return None;
        }
        let text = |k: &str| v[k].as_str().map(str::to_owned);
        Some(Self {
            issue_id: text("issue_id")?,
            diff_hash: text("diff_hash")?,
            approver: text("approver")?,
            nonce: text("nonce")?,
            expires: v["expires"].as_u64()?,
            sig: hex::decode(v["sig"].as_str()?).ok()?,
        })
    }
}
