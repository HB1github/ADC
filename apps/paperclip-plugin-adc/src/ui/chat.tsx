import { useEffect, useRef, useState } from "react";
import { useHostContext, useHostNavigation, usePluginAction, usePluginData, type PluginSidebarProps } from "@paperclipai/plugin-sdk/ui";
import { ClassBadge as Badge, btn } from "./index.js";

/**
 * Chat-Assistent (P0.5, ADR-0034): Text zuerst, Sprache kommt spaeter.
 *
 * Die Seite rechnet nicht selbst. Sie schickt die Nachricht an die Aktion `chat`, die in der VM
 * klassifiziert (adc-core) und die erlaubten Schritte ueber den read-only MCP-Server ausfuehrt.
 * Antworten sind ehrlich: was ein Modell oder einen Menschen braucht, steht als "offen" da statt
 * als erfundene Antwort. Ohne gueltige Audit-Kette ist der Assistent gesperrt (fail-closed).
 */

type TaskRow = {
  task_id: string; goal: string; state: string; cls: string; role: string;
  steps: number; open_steps: number;
};

type Answer = {
  ok: boolean; task_id?: string; state?: string; text: string; cls?: string;
  class_reason?: string; reason?: string; needs?: string; hits?: number; step?: number;
};

type Msg = { role: "user" | "assistant"; text: string; cls?: string; needs?: string; hits?: number; reason?: string };

const NEEDS: Record<string, string> = {
  model: "Entwurf braucht das Modell",
  hitl: "wartet auf Freigabe",
  steps: "Schritte offen",
};

const STATE: Record<string, string> = {
  planning: "geplant", running: "laeuft", awaiting_approval: "wartet auf Freigabe",
  done: "fertig", escalated: "eskaliert", aborted: "abgebrochen",
};

export function AdcChatPage() {
  const ctx = useHostContext();
  const tasks = usePluginData<{ tasks: TaskRow[] }>("chat-tasks", {});
  const chat = usePluginAction("chat");
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [task, setTask] = useState<TaskRow | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const end = useRef<HTMLDivElement | null>(null);
  // "Neue Aufgabe" ist eine Entscheidung des Menschen: danach wird auch bei gleichem Wortlaut
  // nicht die alte Aufgabe fortgesetzt. Ohne sie setzt der Assistent eine offene Dublette fort.
  const forceNew = useRef(false);

  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [msgs, busy]);

  async function send() {
    const t = text.trim();
    if (!t || busy) return;
    setNotice(null);
    setBusy(true);
    setMsgs((m) => [...m, { role: "user", text: t }]);
    setText("");
    try {
      const r = (await chat({
        text: t, task_id: task?.task_id ?? null, userId: ctx.userId, new_task: forceNew.current,
      })) as Answer;
      forceNew.current = false;
      const answer = r && typeof r === "object" ? r : { ok: false, text: "Keine Antwort erhalten." };
      setMsgs((m) => [...m, {
        role: "assistant", text: answer.text ?? "Keine Antwort.", cls: answer.cls,
        needs: answer.needs, hits: answer.hits, reason: answer.ok ? undefined : answer.reason,
      }]);
      if (answer.task_id) {
        setTask({
          task_id: answer.task_id, goal: task?.goal ?? t, state: answer.state ?? "running",
          cls: answer.cls ?? task?.cls ?? "", role: "", steps: 0, open_steps: 0,
        });
      }
      if (!answer.ok && answer.reason) setNotice(answer.reason);
      tasks.refresh?.();
    } catch (e: any) {
      setMsgs((m) => [...m, { role: "assistant", text: `Fehler: ${String(e?.message ?? e)}`, reason: "transport" }]);
    } finally {
      setBusy(false);
    }
  }

  function resume(row: TaskRow) {
    setTask(row);
    setMsgs([]);
    setNotice(null);
  }

  return (
    <main className="p-6 space-y-4 max-w-5xl">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold">ADC Assistent</h1>
          <p className="text-xs text-muted-foreground">
            Fragt im Second Brain, fuehrt Schritte aus, zeigt Quellen als Trefferzahl. Kein Freigeben per Chat,
            keine Sprachaufnahme in dieser Stufe.
          </p>
        </div>
        <div className="flex gap-2">
          {task && <span className="rounded-full border px-2 py-0.5 text-xs">{STATE[task.state] ?? task.state}</span>}
          <button className={btn} onClick={() => { forceNew.current = true; setTask(null); setMsgs([]); setNotice(null); }}>Neue Aufgabe</button>
        </div>
      </header>

      <div className="rounded-md border px-3 py-2 text-[13px]" style={{ background: "#e8f5e9", color: "#1b5e20" }}>
        <strong>Hinweis:</strong> Du sprichst mit einem KI-Assistenten. Ergebnisse sind Vorschlaege; Freigaben laufen
        ausschliesslich ueber Passkey oder signierten Token.
      </div>

      <div className="grid gap-4 md:grid-cols-[1fr_260px]">
        <section aria-label="Gespräch" className="rounded-md border flex flex-col h-[420px]">
          <div className="flex-1 overflow-y-auto p-3 space-y-3" aria-live="polite">
            {msgs.length === 0 && (
              <div className="text-sm text-muted-foreground">
                <p className="mb-2">Beispiel: „Pruefe, ob wir fuer die Nord GmbH ein Zahlungsziel von 30 Tagen akzeptieren."</p>
                <p>Der Assistent sucht die Grundlage, nennt die Klasse und sagt, was als Naechstes fehlt.</p>
              </div>
            )}
            {msgs.map((m, i) => (
              <div key={i} className={m.role === "user" ? "flex justify-end" : "flex justify-start"}>
                <div
                  className="max-w-[85%] rounded-lg px-3 py-2 text-sm space-y-1"
                  style={m.role === "user" ? { background: "#e3f2fd" } : { background: "#f5f5f5" }}
                >
                  <div className="whitespace-pre-wrap">{m.text}</div>
                  {(m.cls || m.needs || m.hits != null || m.reason) && (
                    <div className="flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground">
                      {m.cls && <Badge c={m.cls} />}
                      {m.hits != null && <span>{m.hits} Treffer</span>}
                      {m.needs && <span className="rounded-full border px-1.5">{NEEDS[m.needs] ?? m.needs}</span>}
                      {m.reason && <span style={{ color: "#b71c1c" }}>{m.reason}</span>}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {busy && <div className="text-xs text-muted-foreground">klassifiziert, sucht, prueft ...</div>}
            <div ref={end} />
          </div>
          <div className="border-t p-2 space-y-2">
            {notice && <div className="text-xs" style={{ color: "#b71c1c" }}>{notice}</div>}
            <label className="sr-only" htmlFor="adc-chat-input">Nachricht</label>
            <textarea
              id="adc-chat-input"
              className="w-full rounded-md border p-2 text-sm"
              rows={2}
              placeholder="Was soll erledigt werden? (Enter sendet, Shift+Enter neue Zeile)"
              value={text}
              disabled={busy}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
            />
            <div className="flex items-center justify-between">
              <span className="text-[11px] text-muted-foreground">Sprache (Push-to-talk) folgt in Stufe P1.</span>
              <button className={btn} disabled={busy || !text.trim()} onClick={send}>Senden</button>
            </div>
          </div>
        </section>

        <aside className="space-y-2">
          <h2 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Auftraege</h2>
          {(tasks.data?.tasks ?? []).length === 0 && (
            <div className="rounded border border-dashed p-3 text-xs text-muted-foreground">noch keine</div>
          )}
          {(tasks.data?.tasks ?? []).map((t) => (
            <button
              key={t.task_id}
              onClick={() => resume(t)}
              className="w-full rounded-md border p-2 text-left text-[13px] space-y-1 hover:bg-accent"
              aria-current={task?.task_id === t.task_id ? "true" : undefined}
            >
              <div className="flex items-center justify-between gap-2">
                <strong className="truncate">{t.goal}</strong>
                <span className="text-[11px] text-muted-foreground">{STATE[t.state] ?? t.state}</span>
              </div>
              <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
                <Badge c={t.cls} />
                <span>{t.open_steps} offen</span>
                <span>{t.steps} Schritte</span>
              </div>
            </button>
          ))}
        </aside>
      </div>
    </main>
  );
}

export function AdcChatSidebarLink(_p: PluginSidebarProps) {
  const nav = useHostNavigation();
  const href = nav.resolveHref("/adc-chat");
  const active = typeof window !== "undefined" && window.location.pathname === href;
  return (
    <a {...nav.linkProps("/adc-chat")} aria-current={active ? "page" : undefined}
       className={`flex items-center gap-2.5 px-3 py-2 text-[13px] font-medium transition-colors ${active ? "bg-accent text-foreground" : "text-foreground/80 hover:bg-accent/50 hover:text-foreground"}`}>
      <span>ADC Assistent</span>
    </a>
  );
}
