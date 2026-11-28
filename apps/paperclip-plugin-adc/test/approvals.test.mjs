// Freigaben im echten Worker gegen das echte adc-core (ADR-0035, Schritt 5). Braucht ADC_CORE_BIN.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash, generateKeyPairSync, randomBytes, sign } from "node:crypto";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import plugin from "../src/worker.ts";

const CORE = process.env.ADC_CORE_BIN;
const opts = { skip: CORE ? false : "ADC_CORE_BIN fehlt" };
const RP = "localhost", ORIGIN = "http://localhost:3100";
const core = (args, input) => execFileSync(CORE, args, { encoding: "utf8", input, stdio: ["pipe", "pipe", "pipe"] }).trim();
const sha = (b) => createHash("sha256").update(b).digest();

/** Wegwerf-Kette, Wegwerf-Schluessel und ein Software-Authenticator; `trusted` = Passkey steht in approvers.json. */
async function harness(t, { trusted = true } = {}) {
  const dir = mkdtempSync(join(tmpdir(), "adc-approvals-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const file = (name, text) => { writeFileSync(join(dir, name), text); return join(dir, name); };
  const auditSeed = randomBytes(32).toString("hex"), hakanSeed = randomBytes(32).toString("hex");
  const pub = (seed) => core(["pubkey", "--key-stdin"], seed);
  const { publicKey, privateKey } = generateKeyPairSync("ec", { namedCurve: "P-256" });
  const spki = publicKey.export({ type: "spki", format: "der" }).toString("base64url");
  const cfg = {
    coreBin: CORE, auditDb: join(dir, "audit.db"), auditKeyFile: file("audit.key", auditSeed),
    pubkeyFile: file("audit.pub", pub(auditSeed)), approverPubkeyFile: file("hakan.pub", pub(hakanSeed)),
    approversFile: file("approvers.json", JSON.stringify({ rp_id: RP, origin: ORIGIN, approvers: { hakan: { ed25519: pub(hakanSeed), passkeys: trusted ? [{ credential_id: "cred-1", spki }] : [] } } })),
    approverId: "hakan", allowedUserIds: "u1",
  };
  core(["audit-append", "--db", cfg.auditDb, "--audit-key-file", cfg.auditKeyFile, "--event-type", "setup", "--actor", "test", "--payload", "{}"]);
  const calls = [], data = {}, actions = {}, state = new Map();
  await plugin.setup({
    config: { get: async () => cfg },
    data: { register: (k, f) => { data[k] = f; } },
    actions: { register: (k, f) => { actions[k] = f; } },
    state: { get: async ({ stateKey }) => structuredClone(state.get(stateKey) ?? null), set: async ({ stateKey }, v) => void state.set(stateKey, structuredClone(v)) },
    agents: {
      pause: async (id) => void calls.push(`pause ${id}`), resume: async (id) => void calls.push(`resume ${id}`),
      list: async () => [{ id: "a1", name: "qm", status: "paused" }, { id: "a2", name: "dev", status: "idle" }],
    },
  });
  const act = (key, params = {}) => actions[key](params, { actor: { type: "user", userId: "u1" }, companyId: "c1" });
  const events = () => JSON.parse(core(["audit-export", "--db", cfg.auditDb, "--pubkey-file", cfg.pubkeyFile, "--limit", "-1"])).events.reverse().filter((e) => e.event_type !== "setup");
  const verified = () => JSON.parse(core(["verify-approvals", "--db", cfg.auditDb, "--pubkey-file", cfg.pubkeyFile, "--approvers", cfg.approversFile, "--from", "1"]));
  const token = (rq, seed = hakanSeed) => core(["sign-approval", "--issue", rq.issue_id, "--diff-hash", rq.diff_hash, "--approver", "hakan", "--ttl-secs", "900", "--key-stdin"], seed);
  const fileRequest = (id) => JSON.parse(core(["hitl-request", "--db", cfg.auditDb, "--audit-key-file", cfg.auditKeyFile, "--id", id, "--author", "agent:research", "--action", "deploy", "--class", "Internal", "--tier", "T0", "--policy", "p1"]));

  const register = async () => {
    const o = await act("passkey-register-options");
    const cd = Buffer.from(JSON.stringify({ type: "webauthn.create", challenge: o.challenge, origin: ORIGIN })).toString("base64url");
    assert.equal((await act("passkey-register", { challenge: o.challenge, credentialId: "cred-1", publicKeySpki: spki, clientDataJSON: cd })).ok, true);
  };
  /** Challenge holen, signieren, einreichen: wie der Passkey-Knopf der Oberflaeche. */
  const passkey = async (params) => {
    const c = await act("passkey-challenge", params);
    if (!c.ok) return c;
    const cd = Buffer.from(JSON.stringify({ type: "webauthn.get", challenge: c.challenge, origin: ORIGIN }));
    const ad = Buffer.concat([sha(Buffer.from(RP)), Buffer.from([0x05]), Buffer.from([0, 0, 0, 1])]);
    const signature = sign("sha256", Buffer.concat([ad, sha(cd)]), { key: privateKey, dsaEncoding: "der" });
    return act("passkey-approve", { ...params, nonce: c.nonce, credentialId: "cred-1", assertion: { authenticatorData: ad.toString("base64url"), clientDataJSON: cd.toString("base64url"), signature: signature.toString("base64url") } });
  };
  return { cfg, calls, act, data, events, verified, token, fileRequest, register, passkey };
}
const REASON = "Test: bewusst fortsetzen";
const types = (h) => h.events().map((e) => e.event_type);

test("Fortsetzen legt eine echte Anfrage in die Kette und verwendet eine offene wieder", opts, async (t) => {
  const h = await harness(t);
  const rq = await h.act("resume-request", { agentId: "a1" });
  assert.match(rq.issue_id, /^control:resume:a1:[0-9a-f]{16}$/);
  assert.deepEqual(await h.act("resume-request", { agentId: "a1" }), rq);
  assert.notEqual((await h.act("resume-request", { agentId: "a2" })).issue_id, rq.issue_id);
  assert.deepEqual(types(h), ["hitl_request", "hitl_request"]);
  assert.equal(h.events()[0].payload.diff_hash, rq.diff_hash);
});

test("Token: Fortsetzen nach der Freigabe, die die Nachpruefung besteht; danach neue Anfrage", opts, async (t) => {
  const h = await harness(t);
  const rq = await h.act("resume-request", { agentId: "a1" });
  const r = await h.act("agent-resume", { agentId: "a1", reason: REASON, ...rq, token: h.token(rq) });
  assert.deepEqual(r, { ok: true, message: "fortgesetzt" });
  assert.deepEqual(h.calls, ["resume a1"]);
  assert.deepEqual(types(h), ["hitl_request", "hitl_approved", "control_action"]);
  assert.equal(h.verified().ok, true);
  assert.notEqual((await h.act("resume-request", { agentId: "a1" })).issue_id, rq.issue_id);
});

test("Token: ohne gueltige Freigabe wird nicht fortgesetzt", opts, async (t) => {
  const h = await harness(t);
  const rq = await h.act("resume-request", { agentId: "a1" });
  const foreign = h.token(rq, randomBytes(32).toString("hex"));
  const r = await h.act("agent-resume", { agentId: "a1", reason: REASON, ...rq, token: foreign });
  assert.equal(r.ok, false);
  assert.match(r.message, /invalid_signature/);
  assert.deepEqual(h.calls, []);
});

test("Die Freigabe fuer einen Agenten setzt keinen anderen fort", opts, async (t) => {
  const h = await harness(t);
  const rq = await h.act("resume-request", { agentId: "a1" });
  const r = await h.act("agent-resume", { agentId: "a2", reason: REASON, ...rq, token: h.token(rq) });
  assert.deepEqual(r, { ok: false, message: "resume_request_mismatch" });
  assert.deepEqual(h.calls, []);
  assert.deepEqual(types(h), ["hitl_request"]);
});

test("Passkey: Fortsetzen ueber adc-core mit Nachweis in der Kette", opts, async (t) => {
  const h = await harness(t);
  await h.register();
  const rq = await h.act("resume-request", { agentId: "a1" });
  const r = await h.passkey({ kind: "resume", reason: REASON, ...rq });
  assert.deepEqual(r, { ok: true, message: "fortgesetzt" });
  assert.deepEqual(h.calls, ["resume a1"]);
  const approved = h.events().find((e) => e.event_type === "hitl_approved").payload;
  assert.deepEqual([approved.v, approved.method, approved.approver, approved.proof.credential_id], [2, "passkey", "hakan", "cred-1"]);
  assert.equal(h.verified().ok, true);
});

test("Passkey: lehnt adc-core ab, bleibt der Agent pausiert (B7)", opts, async (t) => {
  const h = await harness(t, { trusted: false });
  await h.register();
  const rq = await h.act("resume-request", { agentId: "a1" });
  const r = await h.passkey({ kind: "resume", reason: REASON, ...rq });
  assert.equal(r.ok, false);
  assert.match(r.message, /wrong_credential/);
  assert.deepEqual(h.calls, []);
  assert.ok(!types(h).includes("hitl_approved"));
});

test("Passkey: gewoehnliche Anfrage wird ueber adc-core freigegeben", opts, async (t) => {
  const h = await harness(t);
  await h.register();
  const rq = h.fileRequest("HAK-1");
  assert.deepEqual(await h.passkey({ kind: "approve", ...rq }), { ok: true, message: "freigegeben" });
  assert.equal(h.verified().checked, 1);
  assert.equal(h.verified().ok, true);
  assert.deepEqual(h.calls, []);
});

test("Ohne approversFile gibt es keine Passkey-Freigabe", opts, async (t) => {
  const h = await harness(t);
  await h.register();
  const rq = h.fileRequest("HAK-1");
  delete h.cfg.approversFile;
  const r = await h.passkey({ kind: "approve", ...rq });
  assert.equal(r.ok, false);
  assert.match(r.message, /approversFile/);
  assert.ok(!types(h).includes("hitl_approved"));
});

test("Eine Fortsetzen-Anfrage wird nur beim Agenten freigegeben, sonst verpufft die Freigabe", opts, async (t) => {
  const h = await harness(t);
  await h.register();
  const rq = await h.act("resume-request", { agentId: "a1" });
  assert.deepEqual(await h.act("approve", { ...rq, token: h.token(rq) }), { ok: false, message: "resume_only_via_agents" });
  assert.deepEqual(await h.passkey({ kind: "approve", ...rq }), { ok: false, message: "resume_only_via_agents" });
  assert.deepEqual(types(h), ["passkey_registered", "hitl_request"]);
});

test("Pausieren geschieht immer; ein fehlender Audit-Eintrag wird gemeldet", opts, async (t) => {
  const h = await harness(t);
  h.cfg.auditKeyFile = "/nonexistent";
  const r = await h.act("agent-pause", { agentId: "a2", reason: REASON });
  assert.equal(r.ok, true);
  assert.match(r.message, /^pausiert.*Audit-Eintrag fehlt/);
  const k = await h.act("kill-switch", { reason: REASON });
  assert.match(k.message, /Audit-Eintrag fehlt/);
  assert.deepEqual(h.calls, ["pause a2", "pause a2"]);
});

test("Pausieren mit Audit meldet keine Warnung", opts, async (t) => {
  const h = await harness(t);
  assert.deepEqual(await h.act("agent-pause", { agentId: "a2", reason: REASON }), { ok: true, message: "pausiert" });
  assert.deepEqual(await h.act("kill-switch", { reason: REASON }), { ok: true, message: "1 Agenten pausiert" });
});
