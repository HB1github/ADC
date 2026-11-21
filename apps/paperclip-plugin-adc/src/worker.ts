import { execFileSync } from "node:child_process";
import { definePlugin, runWorker } from "@paperclipai/plugin-sdk";

type Ev = { seq: number; ts: number; event_type: string; actor: string; payload: Record<string, unknown>; hash: string };
type Export = { verify: { ok: boolean; entries: number; anchors: number | null; error: string | null }; events: Ev[] };

const str = (v: unknown) => (typeof v === "string" ? v : null);

/** Nur lesend: ruft `adc-core audit-export` auf (verify + letzte Eintraege), nie Schreibzugriff auf die Kette. */
type Cfg = { auditDb?: string; pubkeyFile?: string; anchorsFile?: string; coreBin?: string };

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
