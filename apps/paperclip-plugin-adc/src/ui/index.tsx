import { useHostNavigation, usePluginData, type PluginSidebarProps } from "@paperclipai/plugin-sdk/ui";

type Run = { run_id: string; actor: string; start_ts: number; end_ts: number; status: string; data_class: string | null; class_reason: string | null; tier: string | null; model: string | null; entries: number };
type Overview = {
  verify: { ok: boolean; entries: number; anchors: number | null; error: string | null };
  runs: Run[];
  classes: Record<string, number>;
  blocked: number;
  events: { seq: number; ts: number; event_type: string; actor: string; hash: string }[];
};

const COLOR: Record<string, string> = { Public: "#2e7d32", Internal: "#1565c0", Confidential: "#ef6c00", Restricted: "#c62828", Secret: "#6a1b9a" };
const EVENT_TEXT: Record<string, string> = {
  run_start: "Lauf gestartet", run_end: "Lauf beendet", run_failed: "Lauf fehlgeschlagen",
  classify_decision: "Datenklasse bestimmt", route_decision: "Routing-Entscheidung (Modell/Tier)", model_call: "Modellaufruf",
};
const REASON_TEXT: Record<string, string> = {
  unmarked_floor: "ohne Veroeffentlichungs-Marker: mind. Confidential", public_unconfirmed: "Public nicht bestaetigt",
  model_raised: "Modell hat angehoben", model_secret_probe: "Geheimnis vom Modell erkannt", no_rule: "keine Regel",
  classify_failed: "Klassifizierung fehlgeschlagen (fail-closed)", not_classified: "nicht klassifiziert",
};
const when = (ts: number) => new Date(ts).toLocaleString("de-DE");
const Badge = ({ c }: { c: string | null }) => (
  <span style={{ background: COLOR[c ?? ""] ?? "#616161", color: "#fff", borderRadius: 4, padding: "1px 6px", fontSize: 12 }}>{c ?? "-"}</span>
);
const Th = ({ children }: { children: string }) => <th className="text-left text-xs font-medium text-muted-foreground border-b px-2 py-1.5">{children}</th>;
const Td = ({ children, mono }: { children: React.ReactNode; mono?: boolean }) => <td className={`px-2 py-1.5 border-b text-[13px] ${mono ? "font-mono" : ""}`}>{children}</td>;

function Status({ v }: { v: Overview["verify"] }) {
  return (
    <div className="rounded-md border px-3 py-2 text-sm" style={{ background: v.ok ? "#e8f5e9" : "#ffebee", color: v.ok ? "#1b5e20" : "#b71c1c" }}>
      <strong>Audit-Kette: {v.ok ? "verifiziert" : "FEHLER"}</strong> · {v.entries} Eintraege{v.anchors != null ? ` · ${v.anchors} Anker` : " · kein Anker geprueft"}
      {v.error ? ` · ${v.error}` : ""}
    </div>
  );
}

export function AdcAuditSidebarLink(_props: PluginSidebarProps) {
  const nav = useHostNavigation();
  const href = nav.resolveHref("/adc");
  const active = typeof window !== "undefined" && window.location.pathname === href;
  return (
    <a {...nav.linkProps("/adc")} aria-current={active ? "page" : undefined}
       className={`flex items-center gap-2.5 px-3 py-2 text-[13px] font-medium transition-colors ${active ? "bg-accent text-foreground" : "text-foreground/80 hover:bg-accent/50 hover:text-foreground"}`}>
      <span>ADC Audit &amp; Sicherheit</span>
    </a>
  );
}

export function AdcAuditWidget() {
  const nav = useHostNavigation();
  const { data, loading, error } = usePluginData<Overview>("overview", { limit: 100 });
  if (loading) return <div className="text-sm">ADC: lade ...</div>;
  if (error || !data) return <div className="text-sm">ADC: nicht verfuegbar ({error?.message})</div>;
  return (
    <section aria-label="ADC Sicherheit" className="space-y-2 text-sm">
      <Status v={data.verify} />
      <div>Laeufe: {data.runs.length} · blockiert: {data.blocked}</div>
      <div className="flex gap-2 flex-wrap">{Object.entries(data.classes).map(([c, n]) => (<span key={c}><Badge c={c} /> {n}</span>))}</div>
      <a {...nav.linkProps("/adc")} className="underline">Details</a>
    </section>
  );
}

export function AdcAuditPage() {
  const { data, loading, error, refresh } = usePluginData<Overview>("overview", { limit: 400 });
  if (loading) return <div className="p-6 text-sm">Lade ...</div>;
  if (error || !data) return <div className="p-6 text-sm">Fehler: {error?.message}</div>;
  return (
    <main className="p-6 space-y-4 max-w-6xl">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">ADC Audit &amp; Sicherheit <span className="text-sm font-normal text-muted-foreground">(nur lesend)</span></h1>
        <button onClick={refresh} className="rounded-md border px-3 py-1 text-sm hover:bg-accent">Aktualisieren</button>
      </div>
      <Status v={data.verify} />
      <p className="text-sm">
        Klassifizierung: {Object.entries(data.classes).map(([c, n]) => (<span key={c} className="mr-2"><Badge c={c} /> {n}</span>))}
        · blockierte Aufrufe: {data.blocked}
      </p>
      <h2 className="text-sm font-semibold">Laeufe</h2>
      <table className="w-full border-collapse">
        <thead><tr>{["Zeit", "Agent", "Status", "Klasse", "Tier", "Modell", "Grund", "Eintraege", "Run-ID"].map((h) => <Th key={h}>{h}</Th>)}</tr></thead>
        <tbody>
          {data.runs.map((r) => (
            <tr key={r.run_id}>
              <Td>{when(r.end_ts)}</Td><Td>{r.actor}</Td>
              <Td><span style={{ color: r.status === "fehlgeschlagen" ? "#c62828" : undefined }}>{r.status}</span></Td>
              <Td><Badge c={r.data_class} /></Td><Td>{r.tier ?? "-"}</Td><Td>{r.model ?? "-"}</Td>
              <Td>{REASON_TEXT[r.class_reason ?? ""] ?? r.class_reason ?? "-"}</Td><Td>{String(r.entries)}</Td><Td mono>{r.run_id.slice(0, 14)}</Td>
            </tr>
          ))}
        </tbody>
      </table>
      <h2 className="text-sm font-semibold">Letzte Eintraege der Kette</h2>
      <table className="w-full border-collapse">
        <thead><tr>{["#", "Zeit", "Ereignis", "Akteur", "Hash"].map((h) => <Th key={h}>{h}</Th>)}</tr></thead>
        <tbody>
          {data.events.map((e) => (
            <tr key={e.seq}><Td>{String(e.seq)}</Td><Td>{when(e.ts)}</Td><Td>{EVENT_TEXT[e.event_type] ?? e.event_type}</Td><Td>{e.actor}</Td><Td mono>{e.hash.slice(0, 12)}</Td></tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
