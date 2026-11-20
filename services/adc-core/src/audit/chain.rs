use sha2::{Digest, Sha256};

pub const GENESIS_PREV: [u8; 32] = [0u8; 32];

fn field(h: &mut Sha256, bytes: &[u8]) {
    h.update((bytes.len() as u64).to_be_bytes());
    h.update(bytes);
}

/// SHA-256 ueber laengenpraefixierte Felder (eindeutige Kodierung, keine Trennzeichen-Mehrdeutigkeit).
pub fn entry_hash(
    seq: i64,
    ts: i64,
    alg: &str,
    event_type: &str,
    actor: &str,
    payload: &str,
    prev_hash: &[u8],
) -> [u8; 32] {
    let mut h = Sha256::new();
    field(&mut h, b"adc-audit-v1");
    field(&mut h, &seq.to_be_bytes());
    field(&mut h, &ts.to_be_bytes());
    field(&mut h, alg.as_bytes());
    field(&mut h, event_type.as_bytes());
    field(&mut h, actor.as_bytes());
    field(&mut h, payload.as_bytes());
    field(&mut h, prev_hash);
    h.finalize().into()
}
