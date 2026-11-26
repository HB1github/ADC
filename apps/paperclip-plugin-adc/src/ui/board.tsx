import { useRef, useState } from "react";
import { useHostContext, useHostNavigation, usePluginData, type PluginSidebarProps } from "@paperclipai/plugin-sdk/ui";
import { ClassBadge as Badge, DecisionCard, btn, whenTs as when, type Inbox, type Item, type Verify } from "./index.js";
import { boardColumns } from "./board-logic.js";

/**
 * Freigabe-Board (ADR-0033, erste Scheibe).
 *
 * Ziehen ist ein Vorschlag, keine Freigabe: eine Karte landet erst in "Freigegeben" oder
 * "Abgelehnt", wenn Passkey bzw. signierter Token bestaetigt wurde. Jede Entscheidung schreibt
 * genau einen Eintrag in die Audit-Kette; die drei Spalten sind aus der Kette gelesen, nicht
 * aus lokalem Zustand. Ist die Kette nicht verifiziert, ist das Board gesperrt (fail-closed).
 *
 * Drag-and-Drop ist HTML5-nativ: das Plugin-Bundle deklariert keine zusaetzliche Abhaengigkeit.
 * Tastatur- und Button-Alternative ist Pflicht und vorhanden ("→ Freigeben", "→ Ablehnen").
 */

const RISK: Record<string, string> = { high: "#c62828", medium: "#ef6c00", low: "#2e7d32" };
const RISK_TEXT: Record<string, string> = { high: "HOCH", medium: "MITTEL", low: "NIEDRIG" };

type Col = "offen" | "freigabe" | "ablehnung";
const COLS: { id: Col; label: string; hint: string }[] = [
  { id: "offen", label: "Offen", hint: "wartet auf Entscheidung" },
  { id: "freigabe", label: "Freigabe", hint: "hier ablegen = Freigabe bestaetigen" },
  { id: "ablehnung", label: "Ablehnung", hint: "hier ablegen = Begruendung angeben" },
];

function BoardStatus({ v }: { v?: Verify | null }) {
  if (!v) return <div className="rounded-md border px-3 py-2 text-sm">Audit-Status unbekannt – Board gesperrt.</div>;
  return (
    <div className="rounded-md border px-3 py-2 text-sm" style={{ background: v.ok ? "#e8f5e9" : "#ffebee", color: v.ok ? "#1b5e20" : "#b71c1c" }}>
      <strong>Audit-Kette: {v.ok ? "verifiziert" : "FEHLER"}</strong> · {v.entries} Eintraege{v.anchors != null ? ` · ${v.anchors} Anker` : ""}
      {v.error ? ` · ${v.error}` : ""}
      {!v.ok ? " · Board gesperrt, bis die Kette wieder stimmt." : ""}
    </div>
  );
}

function Card({ it, locked, onGrab, onMove }: { it: Item; locked: boolean; onGrab: () => void; onMove: (c: Col) => void }) {
  const why = locked ? "Gesperrt: Audit-Kette nicht verifiziert" : undefined;
  return (
    <article
      draggable={!locked}
      onDragStart={(e) => {
        if (locked) { e.preventDefault(); return; }
        e.dataTransfer.setData("text/plain", it.issue_id + "|" + it.diff_hash); e.dataTransfer.effectAllowed = "move"; onGrab();
      }}
      className="rounded-md border p-2.5 space-y-1.5 bg-background cursor-grab active:cursor-grabbing"
    >
      <div className="flex items-center gap-2">
        <span style={{ background: RISK[it.risk] ?? "#616161", color: "#fff", borderRadius: 4, padding: "1px 6px", fontSize: 11 }}>{RISK_TEXT[it.risk] ?? it.risk}</span>
        <strong className="text-[13px]">{it.action}</strong>
      </div>
      <div className="text-xs text-muted-foreground">{it.author} · <Badge c={it.class} /> · {it.tier}</div>
      <div className="text-xs text-muted-foreground">{when(it.ts)}</div>
      <div className="flex gap-1.5">
        <button className="rounded border px-2 py-0.5 text-xs hover:bg-accent disabled:opacity-50 disabled:hover:bg-transparent" disabled={locked} title={why} onClick={() => onMove("freigabe")}>→ Freigeben</button>
        <button className="rounded border px-2 py-0.5 text-xs hover:bg-accent disabled:opacity-50 disabled:hover:bg-transparent" disabled={locked} title={why} onClick={() => onMove("ablehnung")}>→ Ablehnen</button>
      </div>
    </article>
  );
}

export function AdcBoardPage() {
  const ctx = useHostContext();
  const { data, loading, error, refresh } = usePluginData<Inbox>("inbox", { userId: ctx.userId });
  const [focus, setFocus] = useState<{ it: Item; mode: "approve" | "deny" } | null>(null);
  const [dropCol, setDropCol] = useState<Col | null>(null);
  const grabbed = useRef<string | null>(null);

  if (loading) return <div className="p-6 text-sm">Lade ...</div>;
  if (error || !data) return <div className="p-6 text-sm">Fehler: {error?.message}</div>;

  const cols = boardColumns(data);
  const locked = cols.locked;
  const byCol: Record<Col, Item[]> = { offen: cols.offen, freigabe: cols.freigabe, ablehnung: cols.ablehnung };

  const move = (it: Item, col: Col) => {
    if (locked) return;
    if (col === "freigabe") { if (data.caps.approve) setFocus({ it, mode: "approve" }); return; }
    if (col === "ablehnung") { if (data.caps.deny) setFocus({ it, mode: "deny" }); return; }
    setFocus(null);
  };

  const onDrop = (col: Col) => {
    setDropCol(null);
    const raw = grabbed.current;
    grabbed.current = null;
    if (!raw) return;
    const [issue_id, diff_hash] = raw.split("|");
    const it = data.pending.find((p) => p.issue_id === issue_id && p.diff_hash === diff_hash);
    if (it) move(it, col);
  };

  return (
    <main className="p-6 space-y-4 max-w-6xl">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">
          ADC Freigaben <span className="text-sm font-normal text-muted-foreground">({data.pending.length} offen · Rolle {data.caps.role})</span>
        </h1>
        <button onClick={refresh} className={btn}>Aktualisieren</button>
      </div>
      <BoardStatus v={data.verify} />

      <p className="text-sm text-muted-foreground">
        Ziehen ist ein Vorschlag, keine Freigabe: erst die Bestaetigung mit Passkey oder signiertem Token schreibt
        <code className="mx-1">hitl_approved</code> bzw. <code className="mx-1">hitl_denied</code> in die Kette. Ohne Maus
        gehen die Schaltflaechen an jeder Karte.
      </p>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-3" aria-label="Freigabe-Board">
        {COLS.map((col) => (
          <section
            key={col.id}
            aria-label={col.label}
            className="rounded-md border p-2.5 space-y-2 min-h-[180px]"
            style={dropCol === col.id ? { borderColor: "#1565c0", background: "#e3f2fd" } : undefined}
            onDragOver={(e) => { if (locked || col.id === "offen") return; e.preventDefault(); e.dataTransfer.dropEffect = "move"; setDropCol(col.id); }}
            onDragLeave={() => setDropCol((c) => (c === col.id ? null : c))}
            onDrop={(e) => { e.preventDefault(); if (col.id !== "offen") onDrop(col.id); }}
          >
            <header className="flex items-center justify-between text-xs font-semibold uppercase tracking-wide text-muted-foreground">
              <span>{col.label}</span>
              <span className="rounded-full border px-2 text-[11px]">{byCol[col.id].length}</span>
            </header>
            <div className="text-[11px] text-muted-foreground">{col.hint}</div>
            {byCol[col.id].length === 0 && <div className="rounded border border-dashed p-4 text-center text-xs text-muted-foreground">nichts hier</div>}
            {byCol[col.id].map((it) => (
              col.id === "offen"
                ? <Card key={it.issue_id + it.diff_hash} it={it} locked={locked} onGrab={() => { grabbed.current = it.issue_id + "|" + it.diff_hash; }} onMove={(c) => move(it, c)} />
                : (
                  <article key={it.issue_id + it.diff_hash} className="rounded-md border p-2 space-y-1 text-[13px]" style={{ opacity: 0.85 }}>
                    <strong>{it.action}</strong>
                    <div className="text-xs text-muted-foreground">{it.author} · <Badge c={it.class} /></div>
                    <div className="text-xs text-muted-foreground">
                      {it.decided_by ?? "-"} · {it.decided_ts ? when(it.decided_ts) : "-"}
                    </div>
                    {it.reason ? <div className="text-xs">{it.reason}</div> : null}
                  </article>
                )
            ))}
          </section>
        ))}
      </div>

      {locked && <div className="rounded-md border p-3 text-sm" style={{ color: "#b71c1c" }}>Gesperrt: die Audit-Kette ist nicht verifiziert. Freigaben sind erst nach Reparatur moeglich.</div>}
      {!locked && !data.caps.approve && data.pending.length > 0 && (
        <div className="rounded-md border p-3 text-sm">Deine Rolle darf nicht freigeben (nur lesen/ablehnen je nach Rolle).</div>
      )}

      {focus && (
        <div className="space-y-2">
          <h2 className="text-sm font-semibold">{focus.mode === "approve" ? "Freigabe bestaetigen" : "Ablehnung begruenden"}</h2>
          <DecisionCard
            key={focus.it.issue_id + focus.it.diff_hash + focus.mode}
            it={focus.it}
            caps={data.caps}
            initialMode={focus.mode}
            done={() => { setFocus(null); refresh(); }}
          />
        </div>
      )}
    </main>
  );
}

export function AdcBoardSidebarLink(_p: PluginSidebarProps) {
  const nav = useHostNavigation();
  const href = nav.resolveHref("/adc-board");
  const active = typeof window !== "undefined" && window.location.pathname === href;
  return (
    <a {...nav.linkProps("/adc-board")} aria-current={active ? "page" : undefined}
       className={`flex items-center gap-2.5 px-3 py-2 text-[13px] font-medium transition-colors ${active ? "bg-accent text-foreground" : "text-foreground/80 hover:bg-accent/50 hover:text-foreground"}`}>
      <span>ADC Freigaben</span>
    </a>
  );
}
