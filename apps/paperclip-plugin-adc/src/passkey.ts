import { createHash, createPublicKey, randomBytes } from "node:crypto";
import { challengeFor, verifyAssertion, type Assertion } from "./webauthn.js";

/** Passkey-Ablauf (ADR-0027): Registrierung (einmalig, TOFU) und Challenge/Assertion je Freigabe. Speicher und Uhr sind injiziert (testbar). */
export type Store = { get(key: string): Promise<any>; set(key: string, value: unknown): Promise<void> };
export type PkCfg = { rpId: string; origin: string; allowReplace: boolean };
export type Res<T = {}> = ({ ok: true } & T) | { ok: false; reason: string };

const TTL_SECS = 300;
const nowSecs = () => Math.floor(Date.now() / 1000);

/** `owner`: Passkey je Nutzer (`passkey:<userId>`); `legacy` = dieser Nutzer besitzt den frueheren globalen Eintrag `passkey` (Altbestand, wird beim naechsten Schreiben uebernommen). Ohne `owner` gilt der globale Eintrag. */
export function createPasskeyService(store: Store, cfg: PkCfg, now: () => number = nowSecs, owner?: { userId: string; legacy: boolean }) {
  const REG = owner ? `passkey:${owner.userId}` : "passkey";
  const getReg = async () => (await store.get(REG)) ?? (owner?.legacy ? await store.get("passkey") : null);
  return {
    async status() {
      const p = await getReg();
      const publicKeySpki = (p?.publicKeySpki as string | undefined) ?? null;
      // Oeffentliche Werte fuer approvers.json; der Fingerabdruck wird mit dem auf dem Host verglichen (ADR-0035, 4.4).
      const fingerprint = publicKeySpki ? createHash("sha256").update(Buffer.from(publicKeySpki, "base64url")).digest("hex") : null;
      return { registered: !!p, credentialId: (p?.credentialId as string | undefined) ?? null, publicKeySpki, fingerprint, rpId: cfg.rpId, origin: cfg.origin };
    },

    async registerOptions(userId: string): Promise<Res<{ challenge: string; rpId: string; userId: string; userName: string }>> {
      if ((await getReg()) && !cfg.allowReplace) return { ok: false, reason: "passkey_already_registered" };
      const challenge = randomBytes(32).toString("base64url");
      await store.set("pkreg:" + challenge, { expires: now() + TTL_SECS, used: false });
      return { ok: true, challenge, rpId: cfg.rpId, userId: Buffer.from(userId).toString("base64url"), userName: userId };
    },

    async register(i: { challenge: string; credentialId: string; publicKeySpki: string; clientDataJSON: string }): Promise<Res> {
      const rec = await store.get("pkreg:" + i.challenge);
      if (!rec || rec.used || rec.expires <= now()) return { ok: false, reason: "registration_challenge_invalid" };
      await store.set("pkreg:" + i.challenge, { ...rec, used: true });
      if ((await getReg()) && !cfg.allowReplace) return { ok: false, reason: "passkey_already_registered" };
      let cd: { type?: string; challenge?: string; origin?: string };
      try { cd = JSON.parse(Buffer.from(i.clientDataJSON, "base64url").toString("utf8")); } catch { return { ok: false, reason: "client_data_malformed" }; }
      if (cd.type !== "webauthn.create" || cd.challenge !== i.challenge) return { ok: false, reason: "challenge_mismatch" };
      if (cd.origin !== cfg.origin) return { ok: false, reason: "origin_mismatch" };
      try {
        const k = createPublicKey({ key: Buffer.from(i.publicKeySpki, "base64url"), format: "der", type: "spki" });
        if (k.asymmetricKeyType !== "ec" || k.asymmetricKeyDetails?.namedCurve !== "prime256v1") return { ok: false, reason: "key_not_es256" };
      } catch { return { ok: false, reason: "public_key_invalid" }; }
      await store.set(REG, { credentialId: i.credentialId, publicKeySpki: i.publicKeySpki, signCount: 0, ts: now() });
      return { ok: true };
    },

    /** Challenge fuer genau eine Aktion; Gueltigkeit der Anfrage prueft der Aufrufer vorher. */
    async challenge(c: { issue_id: string; diff_hash: string }): Promise<Res<{ nonce: string; expires: number; challenge: string; rpId: string; credentialId: string }>> {
      const p = await getReg();
      if (!p) return { ok: false, reason: "no_passkey" };
      const ch = { issue_id: c.issue_id, diff_hash: c.diff_hash, expires: now() + TTL_SECS, nonce: randomBytes(16).toString("hex") };
      await store.set("pkchal:" + ch.nonce, { ...ch, used: false, uid: owner?.userId ?? null });
      return { ok: true, nonce: ch.nonce, expires: ch.expires, challenge: challengeFor(ch), rpId: cfg.rpId, credentialId: p.credentialId };
    },

    /** Verbraucht die Challenge (einmalig, auch bei Fehlversuch) und prueft die Assertion. */
    async consume(i: { nonce: string; credentialId: string; assertion: Assertion }): Promise<Res<{ issue_id: string; diff_hash: string; expires: number }>> {
      const p = await getReg();
      if (!p) return { ok: false, reason: "no_passkey" };
      const rec = await store.get("pkchal:" + i.nonce);
      if (!rec) return { ok: false, reason: "unknown_nonce" };
      if (rec.used) return { ok: false, reason: "replay" };
      await store.set("pkchal:" + i.nonce, { ...rec, used: true });
      if (rec.expires <= now()) return { ok: false, reason: "expired" };
      if (owner && rec.uid !== owner.userId) return { ok: false, reason: "wrong_user" };
      if (i.credentialId !== p.credentialId) return { ok: false, reason: "wrong_credential" };
      const v = verifyAssertion({ publicKeySpki: p.publicKeySpki, rpId: cfg.rpId, origin: cfg.origin, challenge: challengeFor(rec), assertion: i.assertion });
      if (!v.ok) return { ok: false, reason: v.reason };
      if (v.signCount > 0 && v.signCount <= (p.signCount ?? 0)) return { ok: false, reason: "signcount_regression" };
      await store.set(REG, { ...p, signCount: Math.max(v.signCount, p.signCount ?? 0) });
      return { ok: true, issue_id: rec.issue_id, diff_hash: rec.diff_hash, expires: rec.expires };
    },
  };
}
