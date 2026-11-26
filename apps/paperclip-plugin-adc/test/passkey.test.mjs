import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash, generateKeyPairSync, sign } from "node:crypto";
import { createPasskeyService } from "../src/passkey.ts";
import { challengeFor } from "../src/webauthn.ts";

const RP = "localhost", ORIGIN = "http://localhost:3100";
const sha = (b) => createHash("sha256").update(b).digest();
const mem = () => { const m = new Map(); return { get: async (k) => (m.has(k) ? structuredClone(m.get(k)) : null), set: async (k, v) => void m.set(k, structuredClone(v)), m }; };
const keys = () => generateKeyPairSync("ec", { namedCurve: "P-256" });

/** Software-Authenticator (Registrierung + Assertion). */
function device() {
  const { publicKey, privateKey } = keys();
  const spki = publicKey.export({ type: "spki", format: "der" }).toString("base64url");
  return {
    spki, credentialId: "cred-1",
    create: (challenge, origin = ORIGIN) => ({ challenge, credentialId: "cred-1", publicKeySpki: spki, clientDataJSON: Buffer.from(JSON.stringify({ type: "webauthn.create", challenge, origin })).toString("base64url") }),
    get: (ch, count = 1, flags = 0x05) => {
      const cd = Buffer.from(JSON.stringify({ type: "webauthn.get", challenge: challengeFor(ch), origin: ORIGIN }));
      const ad = Buffer.concat([sha(Buffer.from(RP)), Buffer.from([flags]), Buffer.from([0, 0, 0, count])]);
      return { authenticatorData: ad.toString("base64url"), clientDataJSON: cd.toString("base64url"), signature: sign("sha256", Buffer.concat([ad, sha(cd)]), { key: privateKey, dsaEncoding: "der" }).toString("base64url") };
    },
  };
}
async function setup(t = { now: 1_000_000 }, opts = {}) {
  const store = mem(), dev = device();
  const svc = createPasskeyService(store, { rpId: RP, origin: ORIGIN, allowReplace: false, ...opts }, () => t.now);
  const o = await svc.registerOptions("board:u1");
  assert.equal((await svc.register(dev.create(o.challenge))).ok, true);
  return { svc, dev, store, t };
}
const ask = async (svc) => {
  const c = await svc.challenge({ issue_id: "req-A", diff_hash: "sha256:aa" });
  return { c, ch: { issue_id: "req-A", diff_hash: "sha256:aa", expires: c.expires, nonce: c.nonce } };
};

test("Registrierung nur einmal (kein Austausch ohne Admin-Flag)", async () => {
  const { svc } = await setup();
  assert.equal((await svc.registerOptions("board:u1")).reason, "passkey_already_registered");
});
test("Registrierung: falscher Origin, Replay der Challenge, fremder Schluesseltyp", async () => {
  const store = mem(), dev = device();
  const svc = createPasskeyService(store, { rpId: RP, origin: ORIGIN, allowReplace: false }, () => 5);
  let o = await svc.registerOptions("u");
  assert.equal((await svc.register(dev.create(o.challenge, "http://evil.example"))).reason, "origin_mismatch");
  assert.equal((await svc.register(dev.create(o.challenge))).reason, "registration_challenge_invalid");
  o = await svc.registerOptions("u");
  const ed = generateKeyPairSync("ed25519").publicKey.export({ type: "spki", format: "der" }).toString("base64url");
  assert.equal((await svc.register({ ...dev.create(o.challenge), publicKeySpki: ed })).reason, "key_not_es256");
});
test("Freigabe mit gueltiger Assertion; Challenge nur einmal verwendbar", async () => {
  const { svc, dev } = await setup();
  const { c, ch } = await ask(svc);
  const r = await svc.consume({ nonce: c.nonce, credentialId: dev.credentialId, assertion: dev.get(ch) });
  assert.deepEqual(r, { ok: true, issue_id: "req-A", diff_hash: "sha256:aa", expires: c.expires });
  assert.equal((await svc.consume({ nonce: c.nonce, credentialId: dev.credentialId, assertion: dev.get(ch, 2) })).reason, "replay");
});
test("abgelaufene Challenge abgelehnt", async () => {
  const { svc, dev, t } = await setup();
  const { c, ch } = await ask(svc);
  t.now += 301;
  assert.equal((await svc.consume({ nonce: c.nonce, credentialId: dev.credentialId, assertion: dev.get(ch) })).reason, "expired");
});
test("Assertion fuer andere Anfrage (anderer Diff-Hash) abgelehnt", async () => {
  const { svc, dev } = await setup();
  const { c, ch } = await ask(svc);
  const r = await svc.consume({ nonce: c.nonce, credentialId: dev.credentialId, assertion: dev.get({ ...ch, diff_hash: "sha256:bb" }) });
  assert.equal(r.reason, "challenge_mismatch");
});
test("unbekannte Nonce, falsche Credential-ID, fehlende Nutzerverifikation", async () => {
  const { svc, dev } = await setup();
  assert.equal((await svc.consume({ nonce: "x", credentialId: dev.credentialId, assertion: dev.get({}) })).reason, "unknown_nonce");
  let { c, ch } = await ask(svc);
  assert.equal((await svc.consume({ nonce: c.nonce, credentialId: "other", assertion: dev.get(ch) })).reason, "wrong_credential");
  ({ c, ch } = await ask(svc));
  assert.equal((await svc.consume({ nonce: c.nonce, credentialId: dev.credentialId, assertion: dev.get(ch, 1, 0x01) })).reason, "user_not_verified");
});
test("Signaturzaehler darf nicht zurueckgehen (Klon-Erkennung)", async () => {
  const { svc, dev } = await setup();
  let { c, ch } = await ask(svc);
  assert.equal((await svc.consume({ nonce: c.nonce, credentialId: dev.credentialId, assertion: dev.get(ch, 5) })).ok, true);
  ({ c, ch } = await ask(svc));
  assert.equal((await svc.consume({ nonce: c.nonce, credentialId: dev.credentialId, assertion: dev.get(ch, 5) })).reason, "signcount_regression");
});
test("ohne registrierten Passkey keine Challenge", async () => {
  const svc = createPasskeyService(mem(), { rpId: RP, origin: ORIGIN, allowReplace: false });
  assert.equal((await svc.challenge({ issue_id: "a", diff_hash: "b" })).reason, "no_passkey");
});

test("Passkey je Nutzer: ein Admin kann nicht mit dem Passkey/der Challenge eines anderen freigeben", async () => {
  const store = mem(), t = { now: 1_000_000 };
  const cfg = { rpId: RP, origin: ORIGIN, allowReplace: false };
  const a = createPasskeyService(store, cfg, () => t.now, { userId: "A", legacy: false });
  const b = createPasskeyService(store, cfg, () => t.now, { userId: "B", legacy: false });
  const devA = device(), devB = device();
  for (const [svc, dev] of [[a, devA], [b, devB]]) {
    const o = await svc.registerOptions("x");
    assert.equal((await svc.register(dev.create(o.challenge))).ok, true);
  }
  const cA = await a.challenge({ issue_id: "req-A", diff_hash: "sha256:aa" });
  const chA = { issue_id: "req-A", diff_hash: "sha256:aa", expires: cA.expires, nonce: cA.nonce };
  // B versucht, die Challenge von A mit B's Passkey einzuloesen
  const r = await b.consume({ nonce: cA.nonce, credentialId: devB.credentialId, assertion: devB.get(chA) });
  assert.equal(r.reason, "wrong_user");
  // A selbst kann sie nicht mehr einloesen (Challenge beim Fehlversuch verbraucht) - neue Challenge, richtiger Nutzer
  const c2 = await a.challenge({ issue_id: "req-A", diff_hash: "sha256:aa" });
  const ch2 = { issue_id: "req-A", diff_hash: "sha256:aa", expires: c2.expires, nonce: c2.nonce };
  assert.equal((await a.consume({ nonce: c2.nonce, credentialId: devA.credentialId, assertion: devA.get(ch2) })).ok, true);
  // Status je Nutzer getrennt
  assert.equal((await a.status()).credentialId, devA.credentialId);
  assert.equal((await b.status()).credentialId, devB.credentialId);
});

test("Altbestand: der erste Admin uebernimmt den frueheren globalen Passkey", async () => {
  const store = mem(), t = { now: 1_000_000 };
  const cfg = { rpId: RP, origin: ORIGIN, allowReplace: false };
  const dev = device();
  const old = createPasskeyService(store, cfg, () => t.now); // Iteration 4/5: globaler Eintrag
  const o = await old.registerOptions("x");
  assert.equal((await old.register(dev.create(o.challenge))).ok, true);
  const owner = createPasskeyService(store, cfg, () => t.now, { userId: "A", legacy: true });
  const other = createPasskeyService(store, cfg, () => t.now, { userId: "B", legacy: false });
  assert.equal((await owner.status()).registered, true);
  assert.equal((await other.status()).registered, false, "andere Nutzer erben den Altbestand nicht");
  const c = await owner.challenge({ issue_id: "req-A", diff_hash: "sha256:aa" });
  const ch = { issue_id: "req-A", diff_hash: "sha256:aa", expires: c.expires, nonce: c.nonce };
  assert.equal((await owner.consume({ nonce: c.nonce, credentialId: dev.credentialId, assertion: dev.get(ch, 3) })).ok, true);
});

test("Status liefert Public Key und Fingerabdruck fuer die Host-Datei (gleicher Wert wie auf dem Host)", async () => {
  const store = mem();
  const vector = JSON.parse(readFileSync(new URL("../../../services/adc-core/tests/fixtures/passkey_vector.json", import.meta.url)));
  await store.set("passkey", { credentialId: "cred-1", publicKeySpki: vector.spki, signCount: 0 });
  const s = await createPasskeyService(store, { rpId: RP, origin: ORIGIN, allowReplace: false }).status();
  assert.equal(s.publicKeySpki, vector.spki);
  assert.equal(s.fingerprint, "bf201a9020bf8ed938291fcd1dcaf3e1a4af3b49ea233e6aa9dbf38021dd06d0");
});
