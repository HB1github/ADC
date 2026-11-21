import { createHash, createPublicKey, verify } from "node:crypto";

/** WebAuthn-Assertion-Pruefung (ADR-0027) nur mit node:crypto: ES256 (P-256), keine Fremdabhaengigkeit. Alle Binaerwerte base64url. */
export type Assertion = { authenticatorData: string; clientDataJSON: string; signature: string };
export type Challenge = { issue_id: string; diff_hash: string; expires: number; nonce: string };
export type Verdict = { ok: true; signCount: number } | { ok: false; reason: string };

const sha256 = (b: Buffer) => createHash("sha256").update(b).digest();
const FLAG_UP = 0x01;
const FLAG_UV = 0x04;

/** Challenge = SHA-256 ueber die kanonische Freigabe (Anfrage, Diff-Hash, Ablauf, Nonce): bindet die Signatur an genau eine Aktion. */
export function challengeFor(c: Challenge): string {
  const canon = JSON.stringify({ v: 1, issue_id: c.issue_id, diff_hash: c.diff_hash, expires: c.expires, nonce: c.nonce });
  return sha256(Buffer.from(canon)).toString("base64url");
}

export function verifyAssertion(o: { publicKeySpki: string; rpId: string; origin: string; challenge: string; assertion: Assertion }): Verdict {
  let cd: { type?: string; challenge?: string; origin?: string; crossOrigin?: boolean };
  const clientData = Buffer.from(o.assertion.clientDataJSON, "base64url");
  try { cd = JSON.parse(clientData.toString("utf8")); } catch { return { ok: false, reason: "client_data_malformed" }; }
  if (cd.type !== "webauthn.get") return { ok: false, reason: "wrong_type" };
  if (cd.challenge !== o.challenge) return { ok: false, reason: "challenge_mismatch" };
  if (cd.origin !== o.origin) return { ok: false, reason: "origin_mismatch" };
  if (cd.crossOrigin === true) return { ok: false, reason: "cross_origin" };
  const authData = Buffer.from(o.assertion.authenticatorData, "base64url");
  if (authData.length < 37) return { ok: false, reason: "authdata_malformed" };
  if (!authData.subarray(0, 32).equals(sha256(Buffer.from(o.rpId)))) return { ok: false, reason: "rpid_mismatch" };
  const flags = authData[32];
  if (!(flags & FLAG_UP)) return { ok: false, reason: "user_not_present" };
  if (!(flags & FLAG_UV)) return { ok: false, reason: "user_not_verified" };
  let key;
  try {
    key = createPublicKey({ key: Buffer.from(o.publicKeySpki, "base64url"), format: "der", type: "spki" });
  } catch { return { ok: false, reason: "public_key_invalid" }; }
  if (key.asymmetricKeyType !== "ec" || key.asymmetricKeyDetails?.namedCurve !== "prime256v1") return { ok: false, reason: "key_not_es256" };
  const signed = Buffer.concat([authData, sha256(clientData)]);
  let good = false;
  try { good = verify("sha256", signed, { key, dsaEncoding: "der" }, Buffer.from(o.assertion.signature, "base64url")); } catch { good = false; }
  if (!good) return { ok: false, reason: "invalid_signature" };
  return { ok: true, signCount: authData.readUInt32BE(33) };
}
