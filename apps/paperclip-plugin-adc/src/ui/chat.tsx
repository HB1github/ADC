import { useEffect, useRef, useState } from "react";
import { useHostContext, useHostNavigation, usePluginAction, usePluginData, type PluginSidebarProps } from "@paperclipai/plugin-sdk/ui";
import { ClassBadge as Badge, btn } from "./index.js";

/**
 * Chat-Assistent (P0.5/P1, ADR-0034): Text zuerst, Sprache als Push-to-talk.
 *
 * Die Seite rechnet nicht selbst. Sie schickt die Nachricht an die Aktion `chat`, die in der VM
 * klassifiziert (adc-core) und die erlaubten Schritte ueber den read-only MCP-Server ausfuehrt.
 * Antworten sind ehrlich: was ein Modell oder einen Menschen braucht, steht als "offen" da statt
 * als erfundene Antwort. Ohne gueltige Audit-Kette ist der Assistent gesperrt (fail-closed).
 *
 * Sprache (P1): Das Mikrofon nimmt nur waehrend des Drueckens auf. Das Transkript geht als Text in
 * **denselben** Weg wie getippte Nachrichten (Aktion `chat`), damit Klassengrenze, Rollenpruefung
 * und Audit identisch sind; Audio wird nach dem Transkript verworfen. Vorlesen laeuft ueber
 * `voice-say`, das die Redaktion aus P0.3 nutzt - gesperrte Antworten werden als Sperre gesprochen.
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
  const transcribe = usePluginAction("voice-transcribe");
  const say = usePluginAction("voice-say");
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [task, setTask] = useState<TaskRow | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [readAloud, setReadAloud] = useState(true);
  const [recording, setRecording] = useState(false);
  const [voiceBusy, setVoiceBusy] = useState(false);
  const end = useRef<HTMLDivElement | null>(null);
  // "Neue Aufgabe" ist eine Entscheidung des Menschen: danach wird auch bei gleichem Wortlaut
  // nicht die alte Aufgabe fortgesetzt. Ohne sie setzt der Assistent eine offene Dublette fort.
  const forceNew = useRef(false);
  const rec = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const audio = useRef<HTMLAudioElement | null>(null);

  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [msgs, busy]);

  /** Antwort vorlesen; gesperrte Antworten kommen als Sperrhinweis zurueck. */
  async function speak(t: string) {
    try {
      const r = (await say({ text: t, userId: ctx.userId })) as
        { ok: boolean; audio?: string; message?: string; blocked?: boolean };
      if (!r?.ok || !r.audio) return;
      if (r.blocked) setNotice("Diese Antwort enthaelt Daten, die nicht vorgelesen werden \u2013 gesprochen wird nur der Hinweis.");
      audio.current?.pause();
      const a = new Audio(`data:audio/wav;base64,${r.audio}`);
      audio.current = a;
      await a.play().catch(() => { /* Autoplay-Sperre des Browsers: Text bleibt lesbar */ });
    } catch { /* Vorlesen ist Komfort, nie Bedingung */ }
  }

  /** Push-to-talk: Aufnahme startet beim Druecken, endet beim Loslassen. */
  async function startRecording() {
    if (recording || busy || voiceBusy) return;
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setNotice("Dieser Browser gibt kein Mikrofon frei (HTTPS oder localhost noetig).");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mime = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg"].find(
        (m) => typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported?.(m),
      );
      const mr = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      chunks.current = [];
      mr.ondataavailable = (e) => { if (e.data?.size) chunks.current.push(e.data); };
      mr.onstop = () => {
        stream.getTracks().forEach((tr) => tr.stop());
        void finishRecording(mr.mimeType || "audio/webm");
      };
      rec.current = mr;
      setNotice(null);
      mr.start();
      setRecording(true);
    } catch (e: any) {
      setNotice(`Mikrofon nicht verfuegbar: ${String(e?.message ?? e)}`);
    }
  }

  function stopRecording() {
    if (!recording) return;
    setRecording(false);
    rec.current?.stop();
    rec.current = null;
  }

  async function finishRecording(mime: string) {
    const blob = new Blob(chunks.current, { type: mime });
    chunks.current = [];
    if (blob.size < 1200) { setNotice("Aufnahme zu kurz."); return; }
    setVoiceBusy(true);
    try {
      const audio64 = await new Promise<string>((resolve, reject) => {
        const fr = new FileReader();
        fr.onload = () => resolve(String(fr.result).split(",")[1] ?? "");
        fr.onerror = () => reject(fr.error);
        fr.readAsDataURL(blob);
      });
      const ext = mime.includes("ogg") ? "ogg" : "webm";
      const r = (await transcribe({ audio: audio64, ext, userId: ctx.userId })) as
        { ok: boolean; text?: string; message?: string; seconds?: number };
      if (!r?.ok || !r.text) { setNotice(r?.message ?? "Keine Sprache erkannt."); return; }
      await send(r.text, true);
    } catch (e: any) {
      setNotice(`Sprache fehlgeschlagen: ${String(e?.message ?? e)}`);
    } finally {
      setVoiceBusy(false);
    }
  }

  async function send(spokenText?: string, spoken = false) {
    const t = (spokenText ?? text).trim();
    if (!t || busy) return;
    setNotice(null);
    setBusy(true);
    setMsgs((m) => [...m, { role: "user", text: t }]);
    setText("");
    const mode = spoken ? { spoken: true } : {};
    try {
      const r = (await chat({
        text: t, task_id: task?.task_id ?? null, userId: ctx.userId, new_task: forceNew.current, ...mode,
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
      if (readAloud) void speak(answer.text ?? "Keine Antwort.");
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
            Fragt im Second Brain, fuehrt Schritte aus, zeigt Quellen als Trefferzahl. Sprechen per Push-to-talk,
            Vorlesen auf Wunsch – Freigaben nie per Chat oder Stimme.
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
            {recording && <div className="text-xs" style={{ color: "#c62828" }}>nimmt auf – loslassen sendet</div>}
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
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  className={btn}
                  aria-pressed={recording}
                  aria-label="Zum Sprechen gedrueckt halten"
                  disabled={busy || voiceBusy}
                  onPointerDown={(e) => { e.preventDefault(); void startRecording(); }}
                  onPointerUp={stopRecording}
                  onPointerLeave={stopRecording}
                  onKeyDown={(e) => { if (e.key === " " && !e.repeat) { e.preventDefault(); void startRecording(); } }}
                  onKeyUp={(e) => { if (e.key === " ") { e.preventDefault(); stopRecording(); } }}
                  style={recording ? { background: "#ffcdd2", borderColor: "#c62828" } : undefined}
                >
                  {recording ? "● spricht … loslassen" : voiceBusy ? "erkennt …" : "🎙 halten"}
                </button>
                <label className="flex items-center gap-1 text-[11px] text-muted-foreground">
                  <input type="checkbox" checked={readAloud} onChange={(e) => setReadAloud(e.target.checked)} />
                  Antwort vorlesen
                </label>
              </div>
              <button className={btn} disabled={busy || !text.trim()} onClick={() => send()}>Senden</button>
            </div>
            <p className="text-[11px] text-muted-foreground">
              Audio wird nach dem Erkennen sofort geloescht; Secrets, IBAN und Kontaktdaten werden nie vorgelesen.
            </p>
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
