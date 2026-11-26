type Ev = { ts: number; event_type: string; payload: Record<string, unknown> };

/** Zugriffe auf das Second Brain aus der Kette (nur Hashes/Zaehler); Eingaben neueste zuerst. */
export function brainActivity(brokerCalls: Ev[], forgets: Ev[], now: number) {
  const calls = brokerCalls.filter((e) => String(e.payload.tool ?? "").startsWith("brain."));
  const day = now - 86_400_000;
  const recent = calls.filter((e) => e.ts >= day);
  const denied: Record<string, number> = {};
  for (const e of recent) if (e.payload.decision === "deny") { const r = String(e.payload.reason ?? "?"); denied[r] = (denied[r] ?? 0) + 1; }
  return {
    searches_24h: recent.filter((e) => e.payload.tool === "brain.search").length,
    reads_24h: recent.filter((e) => e.payload.tool === "brain.read").length,
    denied_24h: denied,
    forgets_24h: forgets.filter((e) => e.ts >= day).length,
    recent: calls.slice(0, 15).map((e) => ({ ts: e.ts, tool: e.payload.tool, decision: e.payload.decision, reason: e.payload.reason ?? null, hits: e.payload.hits ?? null, run_id: e.payload.run_id ?? null })),
  };
}
