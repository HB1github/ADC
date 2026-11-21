import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash, generateKeyPairSync, sign } from "node:crypto";
import { challengeFor, verifyAssertion } from "../dist/webauthn.js";

const RP = "localhost", ORIGIN = "http://localhost:3100";
const sha = (b) => createHash("sha256").update(b).digest();
const { publicKey, privateKey } = generateKeyPairSync("ec", { namedCurve: "P-256" });
const spki = publicKey.export({ type: "spki", format: "der" }).toString("base64url");
const ch = { issue_id: "control:resume:a1", diff_hash: "sha256:abc", expires: 1800000000, nonce: "n1" };

/** Software-Authenticator: baut eine gueltige Assertion, Abweichungen per Optionen. */
function assertion({ challenge = challengeFor(ch), origin = ORIGIN, rp = RP, flags = 0x05, type = "webauthn.get", key = privateKey, count = 7 } = {}) {
  const cd = Buffer.from(JSON.stringify({ type, challenge, origin, crossOrigin: false }));
  const ad = Buffer.concat([sha(Buffer.from(rp)), Buffer.from([flags]), Buffer.from([0, 0, 0, count])]);
  const sig = sign("sha256", Buffer.concat([ad, sha(cd)]), { key, dsaEncoding: "der" });
  return { authenticatorData: ad.toString("base64url"), clientDataJSON: cd.toString("base64url"), signature: sig.toString("base64url") };
}
const check = (a, o = {}) => verifyAssertion({ publicKeySpki: spki, rpId: RP, origin: ORIGIN, challenge: challengeFor(ch), assertion: a, ...o });

test("gueltige Assertion", () => assert.deepEqual(check(assertion()), { ok: true, signCount: 7 }));
test("andere Challenge (anderer Diff-Hash) abgelehnt", () => {
  const other = challengeFor({ ...ch, diff_hash: "sha256:xyz" });
  assert.equal(check(assertion({ challenge: other })).reason, "challenge_mismatch");
});
test("andere Nonce/Ablauf aendert die Challenge", () => {
  assert.notEqual(challengeFor(ch), challengeFor({ ...ch, nonce: "n2" }));
  assert.notEqual(challengeFor(ch), challengeFor({ ...ch, expires: ch.expires + 1 }));
});
test("falscher Origin abgelehnt", () => assert.equal(check(assertion({ origin: "http://evil.example" })).reason, "origin_mismatch"));
test("falsche rpId abgelehnt", () => assert.equal(check(assertion({ rp: "evil.example" })).reason, "rpid_mismatch"));
test("ohne Nutzerpraesenz/-verifikation abgelehnt", () => {
  assert.equal(check(assertion({ flags: 0x04 })).reason, "user_not_present");
  assert.equal(check(assertion({ flags: 0x01 })).reason, "user_not_verified");
});
test("falscher Typ abgelehnt", () => assert.equal(check(assertion({ type: "webauthn.create" })).reason, "wrong_type"));
test("fremder Schluessel (Signatur ungueltig) abgelehnt", () => {
  const other = generateKeyPairSync("ec", { namedCurve: "P-256" }).privateKey;
  assert.equal(check(assertion({ key: other })).reason, "invalid_signature");
});
test("manipulierte Signatur und Muell abgelehnt", () => {
  const a = assertion();
  a.signature = Buffer.alloc(70, 1).toString("base64url");
  assert.equal(check(a).reason, "invalid_signature");
  assert.equal(check({ authenticatorData: "x", clientDataJSON: "x", signature: "x" }).ok, false);
});
test("kein ES256-Schluessel abgelehnt", () => {
  const ed = generateKeyPairSync("ed25519").publicKey.export({ type: "spki", format: "der" }).toString("base64url");
  assert.equal(check(assertion(), { publicKeySpki: ed }).reason, "key_not_es256");
});
