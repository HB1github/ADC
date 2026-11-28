type Ev = { seq: number; ts: number; event_type: string; actor: string; payload: Record<string, unknown> };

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
      // Nur Ablehnungen im Altbestand kommen ohne diff_hash; eine Freigabe muss passen.
      const anyHash = p.diff_hash == null && e.event_type === "hitl_denied";
      const it = [...items.values()].find((x) => x.issue_id === p.issue_id && (anyHash || x.diff_hash === p.diff_hash) && x.status === "offen");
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

type ExportCfg = { auditDb?: string; pubkeyFile?: string; anchorsFile?: string };

/** Argumente fuer `adc-core audit-export`; `limit` -1 = alle, `eventPrefix` filtert vor dem Limit. */
export function exportArgs(cfg: ExportCfg, limit: number, eventPrefix?: string): string[] {
  if (!cfg.auditDb || !cfg.pubkeyFile) throw new Error("Plugin-Konfiguration: auditDb und pubkeyFile setzen");
  const args = ["audit-export", "--db", cfg.auditDb, "--pubkey-file", cfg.pubkeyFile, "--limit", String(limit)];
  if (eventPrefix) args.push("--event-prefix", eventPrefix);
  if (cfg.anchorsFile) args.push("--anchors", cfg.anchorsFile);
  return args;
}

/** Freigaben duerfen nie aus einem Fenster fallen: alle `hitl_*`-Eintraege, egal wie alt. */
export const inboxExportArgs = (cfg: ExportCfg) => exportArgs(cfg, -1, "hitl_");
