import { usePluginData } from "@paperclipai/plugin-sdk/ui";

type Overview = {
  verify: { ok: boolean; entries: number; anchors: number | null; error: string | null };
  runs: { run_id: string; actor: string; start_ts: number; end_ts: number; status: string; data_class: string | null; class_reason: string | null; tier: string | null; model: string | null; entries: number; hashes: string[] }[];
  classes: Record<string, number>;
  blocked: number;
  events: { seq: number; ts: number; event_type: string; actor: string; hash: string }[];
};

const COLOR: Record<string, string> = { Public: "#2e7d32", Internal: "#1565c0", Confidential: "#ef6c00", Restricted: "#c62828", Secret: "#6a1b9a" };
const when = (ts: number) => new Date(ts).toLocaleString("de-DE");
const Badge = ({ c }: { c: string | null }) => (
  <span style={{ background: COLOR[c ?? ""] ?? "#616161", color: "#fff", borderRadius: 4, padding: "1px 6px", fontSize: 12 }}>{c ?? "-"}</span>
);

function Status({ v }: { v: Overview["verify"] }) {
  return (
    <div style={{ padding: 8, borderRadius: 6, background: v.ok ? "#e8f5e9" : "#ffebee", color: v.ok ? "#1b5e20" : "#b71c1c" }}>
      <strong>Audit-Kette: {v.ok ? "verifiziert" : "FEHLER"}</strong> · {v.entries} Eintraege{v.anchors != null ? ` · ${v.anchors} Anker` : ""}
      {v.error ? ` · ${v.error}` : ""}
    </div>
  );
}

export function AdcAuditWidget() {
  const { data, loading, error } = usePluginData<Overview>("overview", { limit: 100 });
  if (loading) return <div>ADC: lade ...</div>;
  if (error || !data) return <div>ADC: nicht verfuegbar ({error?.message})</div>;
  return (
    <section aria-label="ADC Sicherheit">
      <Status v={data.verify} />
      <div style={{ marginTop: 6 }}>Laeufe: {data.runs.length} · blockiert: {data.blocked}</div>
      <div>{Object.entries(data.classes).map(([c, n]) => (<span key={c} style={{ marginRight: 6 }}><Badge c={c} /> {n}</span>))}</div>
      <a href="adc">Details</a>
    </section>
  );
}

export function AdcAuditPage() {
  const { data, loading, error, refresh } = usePluginData<Overview>("overview", { limit: 400 });
  if (loading) return <div style={{ padding: 16 }}>Lade ...</div>;
  if (error || !data) return <div style={{ padding: 16 }}>Fehler: {error?.message}</div>;
  const th = { textAlign: "left" as const, borderBottom: "1px solid #bbb", padding: "4px 8px" };
  const td = { padding: "4px 8px", borderBottom: "1px solid #eee", fontSize: 13 };
  return (
    <main style={{ padding: 16, maxWidth: 1100 }}>
      <h1 style={{ fontSize: 20 }}>ADC Audit &amp; Sicherheit <small style={{ fontWeight: 400 }}>(nur lesend)</small></h1>
      <Status v={data.verify} />
      <p>
        Klassifizierung: {Object.entries(data.classes).map(([c, n]) => (<span key={c} style={{ marginRight: 8 }}><Badge c={c} /> {n}</span>))}
        · blockierte Aufrufe: {data.blocked} · <button onClick={refresh}>Aktualisieren</button>
      </p>
      <h2 style={{ fontSize: 16 }}>Laeufe</h2>
      <table style={{ borderCollapse: "collapse", width: "100%" }}>
        <thead><tr>{["Zeit", "Agent", "Status", "Klasse", "Tier", "Modell", "Grund", "Eintraege", "Run-ID"].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
        <tbody>
          {data.runs.map((r) => (
            <tr key={r.run_id}>
              <td style={td}>{when(r.end_ts)}</td><td style={td}>{r.actor}</td>
              <td style={{ ...td, color: r.status === "fehlgeschlagen" ? "#c62828" : undefined }}>{r.status}</td>
              <td style={td}><Badge c={r.data_class} /></td><td style={td}>{r.tier ?? "-"}</td><td style={td}>{r.model ?? "-"}</td>
              <td style={td}>{r.class_reason ?? "-"}</td><td style={td}>{r.entries}</td><td style={td}><code>{r.run_id.slice(0, 14)}</code></td>
            </tr>
          ))}
        </tbody>
      </table>
      <h2 style={{ fontSize: 16, marginTop: 16 }}>Letzte Eintraege der Kette</h2>
      <table style={{ borderCollapse: "collapse", width: "100%" }}>
        <thead><tr>{["#", "Zeit", "Ereignis", "Akteur", "Hash"].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
        <tbody>
          {data.events.map((e) => (
            <tr key={e.seq}><td style={td}>{e.seq}</td><td style={td}>{when(e.ts)}</td><td style={td}>{e.event_type}</td><td style={td}>{e.actor}</td><td style={td}><code>{e.hash.slice(0, 12)}</code></td></tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
