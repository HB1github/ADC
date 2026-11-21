import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import { definePlugin, runWorker } from "@paperclipai/plugin-sdk";
import { createPasskeyService } from "./passkey.js";

type Ev = { seq: number; ts: number; event_type: string; actor: string; payload: Record<string, unknown>; hash: string };
type Export = { verify: { ok: boolean; entries: number; anchors: number | null; error: string | null }; events: Ev[] };

const str = (v: unknown) => (typeof v === "string" ? v : null);

/** Nur lesend: ruft `adc-core audit-export` auf (verify + letzte Eintraege), nie Schreibzugriff auf die Kette. */
type Cfg = {
  auditDb?: string; pubkeyFile?: string; anchorsFile?: string; coreBin?: string;
  auditKeyFile?: string; approverPubkeyFile?: string; approverId?: string; allowedUserIds?: string;
  brainIndex?: string; passkeyRpId?: string; passkeyOrigin?: string; passkeyAllowReplace?: string;
};

/** adc-core aufrufen; liefert Erfolg + Ausgabe (stdout) bzw. Fehlertext (stderr). */
function core(cfg: Cfg, args: string[], input?: string): { ok: boolean; out: string } {
  try {
    const out = execFileSync(cfg.coreBin || "adc-core", args, { encoding: "utf8", timeout: 20000, input, stdio: ["pipe", "pipe", "pipe"] });
    return { ok: true, out: out.trim() };
  } catch (e: any) {
    return { ok: false, out: String(e?.stderr ?? e?.stdout ?? e?.message ?? e).trim() };
  }
}

/** Nur freigegebene Board-Nutzer duerfen schreiben (sicher per Default: leere Liste = gesperrt). */
function guard(cfg: Cfg, ctx: { actor: { type: string; userId: string | null } }): string | null {
  const uid = ctx.actor.userId;
  if (ctx.actor.type !== "user" || !uid) return "not_a_board_user";
  const allowed = (cfg.allowedUserIds ?? "").split(",").map((s) => s.trim()).filter(Boolean);
  if (!allowed.length) return "allowedUserIds_not_configured";
  return allowed.includes(uid) ? null : "user_not_allowed";
}

const sha = (s: string) => "sha256:" + createHash("sha256").update(s).digest("hex");
const resumeRequest = (agentId: string) => {
  const id = `control:resume:${agentId}`;
  return { issue_id: id, diff_hash: sha(JSON.stringify({ id, action: "resume", agent: agentId })) };
};

/** Freigabe-Anfragen und Entscheidungen aus der Kette (hitl_request / hitl_approved / hitl_denied / hitl_rejected). */
export function buildInbox(events: Ev[]) {
  const chrono = [...events].sort((a, b) => a.seq - b.seq);
  const items = new Map<string, any>();
  const attempts: any[] = [];
  for (const e of chrono) {
    const p = e.payload as Record<string, any>;
    if (e.event_type === "hitl_request" && typeof p.issue_id === "string") {
      items.set(`${p.issue_id}|${p.diff_hash}`, { ...p, ts: e.ts, seq: e.seq, status: "offen", decided_by: null, decided_ts: null });
    } else if (["hitl_approved", "hitl_denied"].includes(e.event_type)) {
      const it = [...items.values()].find((x) => x.issue_id === p.issue_id && x.status === "offen");
      if (it) { it.status = e.event_type === "hitl_approved" ? "freigegeben" : "abgelehnt"; it.decided_by = p.approver ?? e.actor; it.decided_ts = e.ts; it.reason = p.reason ?? null; }
    } else if (e.event_type === "hitl_rejected") {
      attempts.push({ ts: e.ts, issue_id: p.issue_id, reason: p.reason, actor: e.actor });
    }
  }
  const rank: Record<string, number> = { high: 0, medium: 1, low: 2 };
  const all = [...items.values()];
  const pending = all.filter((x) => x.status === "offen").sort((a, b) => (rank[a.risk] ?? 1) - (rank[b.risk] ?? 1) || a.ts - b.ts);
  const decided = all.filter((x) => x.status !== "offen").sort((a, b) => (b.decided_ts ?? 0) - (a.decided_ts ?? 0));
  return { pending, decided, attempts: attempts.slice(-20).reverse() };
}

function loadExport(cfg: Cfg, limit: number): Export {
  if (!cfg.auditDb || !cfg.pubkeyFile) throw new Error("Plugin-Konfiguration: auditDb und pubkeyFile setzen");
  const args = ["audit-export", "--db", cfg.auditDb, "--pubkey-file", cfg.pubkeyFile, "--limit", String(limit)];
  if (cfg.anchorsFile) args.push("--anchors", cfg.anchorsFile);
  const out = execFileSync(cfg.coreBin || "adc-core", args, { encoding: "utf8", timeout: 20000 });
  return JSON.parse(out) as Export;
}

/** Fasst Eintraege je run_id zu einem Lauf zusammen (Klasse, Tier, Modell, Status). */
export function groupRuns(events: Ev[]) {
  const runs = new Map<string, any>();
  for (const e of [...events].sort((a, b) => a.seq - b.seq)) {
    const id = str(e.payload.run_id);
    if (!id) continue;
    const r = runs.get(id) ?? { run_id: id, actor: e.actor, start_ts: e.ts, end_ts: e.ts, status: "laeuft", data_class: null, class_reason: null, tier: null, model: null, entries: 0, hashes: [] };
    r.entries += 1;
    r.end_ts = e.ts;
    r.hashes.push(e.hash.slice(0, 12));
    if (e.event_type === "run_start") r.actor = e.actor;
    if (e.event_type === "model_call" && e.actor.startsWith("agent:") && e.payload.data_class) {
      r.data_class = str(e.payload.data_class); r.class_reason = str(e.payload.class_reason);
      r.tier = str(e.payload.tier); r.model = str(e.payload.model);
    }
    if (e.event_type === "run_end") r.status = "erfolgreich";
    if (e.event_type === "run_failed") r.status = "fehlgeschlagen";
    runs.set(id, r);
  }
  return [...runs.values()].sort((a, b) => b.end_ts - a.end_ts);
}

const plugin = definePlugin({
  async setup(ctx) {
    const config = async () => (await ctx.config.get()) as Cfg;
    ctx.data.register("inbox", async () => buildInbox(loadExport(await config(), 1000).events));
    ctx.data.register("agents", async (params) => {
      const companyId = String(params.companyId ?? "");
      const cfg = await config();
      const ex = loadExport(cfg, 1000);
      const runs = groupRuns(ex.events);
      const day = Date.now() - 86_400_000;
      const agents = (await ctx.agents.list({ companyId })).map((a: any) => {
        const mine = runs.filter((r) => r.actor === `agent:${a.name}` || r.actor === `agent:${String(a.name).toLowerCase()}`);
        const last = mine[0];
        const stats = {
          runs_24h: mine.filter((r) => r.end_ts >= day).length,
          failed_24h: mine.filter((r) => r.end_ts >= day && r.status === "fehlgeschlagen").length,
          last_run: last ? { ts: last.end_ts, status: last.status, data_class: last.data_class, tier: last.tier, model: last.model } : null,
        };
        return { id: a.id, name: a.name, status: a.status, ...stats, ...resumeRequest(a.id) };
      });
      const events = ex.events.filter((e) => e.event_type === "control_action").slice(0, 30);
      return { agents, actions: events, canWrite: !!(cfg.allowedUserIds ?? "").trim() };
    });
    const audit = (cfg: Cfg, event: string, actor: string, payload: unknown) =>
      core(cfg, ["audit-append", "--db", cfg.auditDb!, "--audit-key-file", cfg.auditKeyFile!, "--event-type", event, "--actor", actor, "--payload", JSON.stringify(payload)]);
    ctx.actions.register("approve", async (params, actx) => {
      const cfg = await config();
      const denied = guard(cfg, actx);
      if (denied) return { ok: false, message: denied };
      if (!cfg.auditKeyFile || !cfg.approverPubkeyFile) return { ok: false, message: "Plugin-Konfiguration: auditKeyFile/approverPubkeyFile fehlen" };
      const id = String(params.issue_id ?? ""), hash = String(params.diff_hash ?? ""), token = String(params.token ?? "");
      const item = buildInbox(loadExport(cfg, 1000).events).pending.find((x) => x.issue_id === id && x.diff_hash === hash);
      if (!item) return { ok: false, message: "unbekannte oder bereits entschiedene Anfrage" };
      const r = core(cfg, ["approve", "--db", cfg.auditDb!, "--audit-key-file", cfg.auditKeyFile, "--approver-pubkey-file", cfg.approverPubkeyFile,
        "--approver-id", cfg.approverId || "hakan", "--issue", id, "--diff-hash", hash, "--author", item.author, "--token-stdin"], token);
      return { ok: r.ok, message: r.out };
    });
    ctx.actions.register("deny", async (params, actx) => {
      const cfg = await config();
      const denied = guard(cfg, actx);
      if (denied) return { ok: false, message: denied };
      const reason = String(params.reason ?? "").trim();
      if (reason.length < 5) return { ok: false, message: "Begruendung (mind. 5 Zeichen) erforderlich" };
      const id = String(params.issue_id ?? "");
      if (!buildInbox(loadExport(cfg, 1000).events).pending.some((x) => x.issue_id === id)) return { ok: false, message: "unbekannte oder bereits entschiedene Anfrage" };
      const r = audit(cfg, "hitl_denied", `board:${actx.actor.userId}`, { issue_id: id, approver: `board:${actx.actor.userId}`, decision: "denied", reason });
      return { ok: r.ok, message: r.ok ? "abgelehnt" : r.out };
    });
    const control = async (cfg: Cfg, actx: any, action: string, agentId: string, reason: string) => {
      const companyId = actx.companyId as string;
      if (action === "pause") await ctx.agents.pause(agentId, companyId);
      else await ctx.agents.resume(agentId, companyId);
      audit(cfg, "control_action", `board:${actx.actor.userId}`, { action, agent_id: agentId, reason });
    };
    const passkeys = async () => {
      const cfg = await config();
      const st = (k: string) => ({ scopeKind: "instance" as const, stateKey: k });
      return createPasskeyService(
        { get: (k) => ctx.state.get(st(k)), set: (k, v) => ctx.state.set(st(k), v) },
        { rpId: cfg.passkeyRpId || "localhost", origin: cfg.passkeyOrigin || "http://localhost:3100", allowReplace: cfg.passkeyAllowReplace === "true" },
      );
    };
    /** Second Brain (nur lesend): Indexzustand aus `adc-core brain-status`, Zugriffe aus der Audit-Kette (nur Hashes/Zaehler). */
    ctx.data.register("brain", async () => {
      const cfg = await config();
      const index = cfg.brainIndex || join(dirname(cfg.auditDb ?? "."), "brain", "index.db");
      const st = core(cfg, ["brain-status", "--index", index]);
      const events = loadExport(cfg, 1000).events;
      const calls = events.filter((e) => e.event_type === "broker_call" && String(e.payload.tool ?? "").startsWith("brain."));
      const day = Date.now() - 86_400_000;
      const recent = calls.filter((e) => e.ts >= day);
      const denied: Record<string, number> = {};
      for (const e of recent) if (e.payload.decision === "deny") { const r = String(e.payload.reason ?? "?"); denied[r] = (denied[r] ?? 0) + 1; }
      return {
        index, available: st.ok, error: st.ok ? null : st.out.slice(0, 200), status: st.ok ? JSON.parse(st.out) : null,
        searches_24h: recent.filter((e) => e.payload.tool === "brain.search").length,
        reads_24h: recent.filter((e) => e.payload.tool === "brain.read").length,
        denied_24h: denied,
        forgets_24h: events.filter((e) => e.event_type === "brain_forget" && e.ts >= day).length,
        recent: calls.slice(0, 15).map((e) => ({ ts: e.ts, tool: e.payload.tool, decision: e.payload.decision, reason: e.payload.reason ?? null, hits: e.payload.hits ?? null, run_id: e.payload.run_id ?? null })),
      };
    });
    ctx.data.register("passkey-status", async () => (await passkeys()).status());
    ctx.actions.register("passkey-register-options", async (_p, actx) => {
      const denied = guard(await config(), actx);
      if (denied) return { ok: false, message: denied };
      const r = await (await passkeys()).registerOptions(`board:${actx.actor.userId}`);
      return r.ok ? r : { ok: false, message: r.reason };
    });
    ctx.actions.register("passkey-register", async (params, actx) => {
      const cfg = await config();
      const denied = guard(cfg, actx);
      if (denied) return { ok: false, message: denied };
      const r = await (await passkeys()).register(params as any);
      if (!r.ok) return { ok: false, message: r.reason };
      audit(cfg, "passkey_registered", `board:${actx.actor.userId}`, { credential_sha256: sha(String((params as any).credentialId)) });
      return { ok: true, message: "Passkey registriert" };
    });
    /** Challenge nur fuer echte, noch offene Anfragen (Freigabe) bzw. fuer das Fortsetzen eines Agenten. */
    ctx.actions.register("passkey-challenge", async (params, actx) => {
      const cfg = await config();
      const denied = guard(cfg, actx);
      if (denied) return { ok: false, message: denied };
      let issue_id: string, diff_hash: string;
      if (params.kind === "resume") {
        if (String(params.reason ?? "").trim().length < 5) return { ok: false, message: "Begruendung (mind. 5 Zeichen) erforderlich" };
        const rq = resumeRequest(String(params.agentId));
        issue_id = rq.issue_id; diff_hash = rq.diff_hash;
      } else {
        issue_id = String(params.issue_id ?? ""); diff_hash = String(params.diff_hash ?? "");
        if (!buildInbox(loadExport(cfg, 1000).events).pending.some((x) => x.issue_id === issue_id && x.diff_hash === diff_hash)) return { ok: false, message: "unbekannte oder bereits entschiedene Anfrage" };
      }
      const r = await (await passkeys()).challenge({ issue_id, diff_hash });
      return r.ok ? r : { ok: false, message: r.reason };
    });
    ctx.actions.register("passkey-approve", async (params, actx) => {
      const cfg = await config();
      const denied = guard(cfg, actx);
      if (denied) return { ok: false, message: denied };
      const r = await (await passkeys()).consume({ nonce: String(params.nonce ?? ""), credentialId: String(params.credentialId ?? ""), assertion: params.assertion as any });
      const approver = cfg.approverId || "hakan";
      if (!r.ok) {
        audit(cfg, "hitl_rejected", `board:${actx.actor.userId}`, { issue_id: String(params.issue_id ?? "?"), decision: "rejected", reason: r.reason, method: "passkey" });
        return { ok: false, message: r.reason };
      }
      const resume = r.issue_id.startsWith("control:resume:");
      if (resume) {
        const agentId = r.issue_id.slice("control:resume:".length);
        const reason = String(params.reason ?? "").trim();
        if (r.diff_hash !== resumeRequest(agentId).diff_hash) return { ok: false, message: "diff_hash_mismatch" };
        if (reason.length < 5) return { ok: false, message: "Begruendung (mind. 5 Zeichen) erforderlich" };
        audit(cfg, "hitl_approved", approver, { issue_id: r.issue_id, diff_hash: r.diff_hash, author: `board:${actx.actor.userId}`, approver, decision: "approved", reason: null, method: "passkey", transition: "Awaiting HITL -> Approved" });
        await control(cfg, actx, "resume", agentId, reason);
        return { ok: true, message: "fortgesetzt" };
      }
      const item = buildInbox(loadExport(cfg, 1000).events).pending.find((x) => x.issue_id === r.issue_id && x.diff_hash === r.diff_hash);
      if (!item) return { ok: false, message: "unbekannte oder bereits entschiedene Anfrage" };
      const w = audit(cfg, "hitl_approved", approver, { issue_id: r.issue_id, diff_hash: r.diff_hash, author: item.author, approver, decision: "approved", reason: null, method: "passkey", transition: "Awaiting HITL -> Approved" });
      return { ok: w.ok, message: w.ok ? "freigegeben" : w.out };
    });
    ctx.actions.register("agent-pause", async (params, actx) => {
      const cfg = await config();
      const denied = guard(cfg, actx);
      if (denied) return { ok: false, message: denied };
      const reason = String(params.reason ?? "").trim();
      if (reason.length < 5) return { ok: false, message: "Begruendung (mind. 5 Zeichen) erforderlich" };
      await control(cfg, actx, "pause", String(params.agentId), reason);
      return { ok: true, message: "pausiert" };
    });
    ctx.actions.register("agent-resume", async (params, actx) => {
      const cfg = await config();
      const denied = guard(cfg, actx);
      if (denied) return { ok: false, message: denied };
      const reason = String(params.reason ?? "").trim();
      if (reason.length < 5) return { ok: false, message: "Begruendung (mind. 5 Zeichen) erforderlich" };
      const agentId = String(params.agentId);
      const rq = resumeRequest(agentId);
      // Risikoerhoehende Aktion: nur mit gueltigem signiertem Token (wie HITL-Freigabe), Autor = Board-Nutzer.
      const r = core(cfg, ["approve", "--db", cfg.auditDb!, "--audit-key-file", cfg.auditKeyFile!, "--approver-pubkey-file", cfg.approverPubkeyFile!,
        "--approver-id", cfg.approverId || "hakan", "--issue", rq.issue_id, "--diff-hash", rq.diff_hash, "--author", `board:${actx.actor.userId}`, "--token-stdin"], String(params.token ?? ""));
      if (!r.ok) return { ok: false, message: r.out };
      await control(cfg, actx, "resume", agentId, reason);
      return { ok: true, message: "fortgesetzt" };
    });
    ctx.actions.register("kill-switch", async (params, actx) => {
      const cfg = await config();
      const denied = guard(cfg, actx);
      if (denied) return { ok: false, message: denied };
      const reason = String(params.reason ?? "").trim();
      if (reason.length < 5) return { ok: false, message: "Begruendung (mind. 5 Zeichen) erforderlich" };
      const companyId = actx.companyId as string;
      const agents = (await ctx.agents.list({ companyId })).filter((a: any) => a.status !== "paused" && a.status !== "terminated");
      for (const a of agents) await control(cfg, actx, "pause", a.id, `kill-switch: ${reason}`);
      audit(cfg, "control_action", `board:${actx.actor.userId}`, { action: "kill_switch", agents: agents.length, reason });
      return { ok: true, message: `${agents.length} Agenten pausiert` };
    });
    ctx.data.register("overview", async (params) => {
      const limit = typeof params.limit === "number" ? params.limit : 300;
      const ex = loadExport((await ctx.config.get()) as Cfg, limit);
      const classes: Record<string, number> = {};
      const blocked = ex.events.filter((e) => e.event_type === "route_decision" && e.payload.decision !== "allow").length;
      for (const e of ex.events) {
        if (e.event_type === "classify_decision") { const c = str(e.payload.class) ?? "?"; classes[c] = (classes[c] ?? 0) + 1; }
      }
      return { verify: ex.verify, runs: groupRuns(ex.events), classes, blocked, events: ex.events.slice(0, 50) };
    });
  },
  async onHealth() {
    return { status: "ok", message: "ADC Audit-Ansicht bereit" };
  },
});

export default plugin;
runWorker(plugin, import.meta.url);
