import { useState } from "react";
import { useHostContext, useHostNavigation, usePluginAction, usePluginData, type PluginSidebarProps } from "@paperclipai/plugin-sdk/ui";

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

function SideLink({ to, label }: { to: string; label: string }) {
  const nav = useHostNavigation();
  const href = nav.resolveHref(to);
  const active = typeof window !== "undefined" && window.location.pathname === href;
  return (
    <a {...nav.linkProps(to)} aria-current={active ? "page" : undefined}
       className={`flex items-center gap-2.5 px-3 py-2 text-[13px] font-medium transition-colors ${active ? "bg-accent text-foreground" : "text-foreground/80 hover:bg-accent/50 hover:text-foreground"}`}>
      <span>{label}</span>
    </a>
  );
}
export function AdcDecisionsSidebarLink(_p: PluginSidebarProps) { return <SideLink to="/adc-decisions" label="ADC Entscheidungen" />; }
export function AdcControlSidebarLink(_p: PluginSidebarProps) { return <SideLink to="/adc-control" label="ADC Steuerung" />; }

const RISK: Record<string, string> = { high: "#c62828", medium: "#ef6c00", low: "#2e7d32" };
const RISK_TEXT: Record<string, string> = { high: "HOCH", medium: "MITTEL", low: "NIEDRIG" };
export type Item = { issue_id: string; diff_hash: string; author: string; action: string; class: string; tier: string; policy: string; risk: string; context_sha256: string | null; ts: number; status: string; decided_by: string | null; decided_ts: number | null; reason?: string | null };
export type Inbox = { verify?: Verify | null; caps: Caps; pending: Item[]; decided: Item[]; attempts: { ts: number; issue_id: string; reason: string; actor: string }[] };
export type Verify = { ok: boolean; entries: number; anchors: number | null; error: string | null };
type Res = { ok: boolean; message: string };
export type Caps = { role: "viewer" | "operator" | "admin"; pause: boolean; deny: boolean; killSwitch: boolean; approve: boolean; resume: boolean; passkey: boolean };
const ROLE_TEXT: Record<string, string> = { viewer: "Betrachter (nur lesen)", operator: "Operator (pausieren, ablehnen, Kill-Switch)", admin: "Admin (alles inkl. Freigaben)" };


const HINTS: [string, string][] = [
  ["malformed_token", "Der Token ist kein gueltiges JSON. Fuege nur die eine Zeile von { bis } ein, ohne Befehl oder Prompt davor."],
  ["expired", "Der Token ist abgelaufen (gilt 15 Minuten). Erzeuge einen neuen Token."],
  ["ttl_too_long", "Der Token gilt zu lange. Erzeuge ihn mit --ttl-secs 900."],
  ["wrong_issue", "Der Token gehoert zu einer anderen Anfrage. Nimm den Befehl aus diesem Dialog."],
  ["diff_hash_mismatch", "Der Token passt nicht zu dieser Anfrage. Nimm den Befehl aus diesem Dialog."],
  ["invalid_signature", "Die Signatur stimmt nicht. Nutze den richtigen Freigabe-Schluessel."],
  ["wrong_approver", "Der Token wurde fuer eine andere Person ausgestellt (--approver)."],
  ["self_approval", "Selbstfreigabe ist nicht erlaubt."],
  ["approver_key_is_agent_key", "Dieser Schluessel gehoert einem Agenten/Dienst und darf nicht freigeben."],
  ["wrong_credential", "Dieser Passkey ist nicht als Freigeber hinterlegt (approvers.json, Admin fragen)."],
  ["unknown_request", "Zu dieser Freigabe gibt es keine Anfrage in der Kette. Bitte den Dialog neu oeffnen."],
  ["already_decided", "Diese Anfrage ist schon entschieden. Bitte den Dialog neu oeffnen."],
  ["resume_only_via_agents", "Fortsetzen wird auf der Seite ADC Agenten bzw. ADC Steuerung freigegeben, nicht hier."],
  ["resume_request_mismatch", "Die Anfrage gehoert zu einem anderen Agenten. Bitte den Dialog neu oeffnen."],
  ["replay", "Dieser Token wurde schon benutzt. Erzeuge einen neuen."],
  ["not_a_board_user", "Nur angemeldete Board-Nutzer duerfen das."],
  ["user_not_allowed", "Dein Konto ist nicht freigeschaltet (Plugin-Konfiguration allowedUserIds, Admin fragen)."],
  ["allowedUserIds_not_configured", "Schreiben ist gesperrt: Der Admin muss erlaubte Nutzer in der Plugin-Konfiguration eintragen."],
  ["passkey_cancelled", "Die Passkey-Abfrage wurde abgebrochen oder ist fehlgeschlagen. Nochmal versuchen (Handy entsperren, Bluetooth an)."],
  ["no_passkey", "Es ist noch kein Passkey eingerichtet (Seite ADC Steuerung)."],
  ["passkey_already_registered", "Es gibt schon einen Passkey. Ein Austausch geht nur durch den Admin (Plugin-Konfiguration)."],
  ["user_not_verified", "Der Passkey wurde ohne Fingerabdruck/PIN bestaetigt. Bitte mit Nutzerverifikation wiederholen."],
  ["challenge_mismatch", "Die Passkey-Antwort passt nicht zu dieser Anfrage. Bitte neu starten."],
  ["origin_mismatch", "Falsche Adresse. Nutze http://localhost:3100."],
  ["rpid_mismatch", "Falsche Adresse. Nutze http://localhost:3100."],
  ["signcount_regression", "Der Passkey wirkt kopiert (Zaehler rueckwaerts). Admin informieren."],
  ["Begruendung", "Bitte eine Begruendung mit mindestens 5 Zeichen eintragen."],
];
/** Technische Fehlercodes in Klartext mit Handlungshinweis (Originalcode bleibt in Klammern sichtbar). */
export const fail = (m: string) => {
  const h = HINTS.find(([k]) => m.includes(k));
  return h ? `Abgelehnt: ${h[1]} (${m.slice(0, 80)})` : "Abgelehnt: " + m;
};

const b64u = {
  enc: (b: ArrayBuffer) => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""),
  dec: (v: string) => Uint8Array.from(atob(v.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (v.length % 4)) % 4)), (c) => c.charCodeAt(0)),
};
type PkStatus = { registered: boolean; credentialId: string | null; publicKeySpki: string | null; fingerprint: string | null; rpId: string; origin: string };
const wrongHost = () => typeof window !== "undefined" && window.location.hostname !== "localhost";

/** Freigabe/Fortsetzen per Passkey (ADR-0027): Server stellt Challenge, Browser signiert mit dem Passkey, Server prueft und schreibt in die Kette. */
function PasskeyButton({ req, reason, onResult }: { req: Record<string, unknown>; reason: string; onResult: (r: Res) => void }) {
  const hostCtx = useHostContext();
  const { data } = usePluginData<PkStatus>("passkey-status", { userId: hostCtx.userId });
  const challenge = usePluginAction("passkey-challenge");
  const approve = usePluginAction("passkey-approve");
  const [busy, setBusy] = useState(false);
  if (!data?.registered) return <div className="text-xs text-muted-foreground">Passkey noch nicht eingerichtet (Seite ADC Steuerung).</div>;
  if (wrongHost()) return <div className="text-xs text-red-700">Passkey geht nur unter http://localhost:3100 (nicht ueber die IP-Adresse).</div>;
  const go = async () => {
    if (req.kind === "resume" && reason.trim().length < 5) return onResult({ ok: false, message: "Begruendung (mind. 5 Zeichen) erforderlich" });
    setBusy(true);
    try {
      const c = (await challenge({ ...req, reason })) as any;
      if (!c.ok) return onResult({ ok: false, message: c.message ?? c.reason });
      let cred: any;
      try {
        cred = await navigator.credentials.get({ publicKey: { challenge: b64u.dec(c.challenge), rpId: c.rpId, allowCredentials: [{ type: "public-key", id: b64u.dec(c.credentialId) }], userVerification: "required", timeout: 120000 } });
      } catch (e: any) { return onResult({ ok: false, message: "passkey_cancelled: " + (e?.message ?? e) }); }
      const r = cred.response;
      onResult((await approve({ nonce: c.nonce, credentialId: b64u.enc(cred.rawId), reason, issue_id: req.issue_id ?? "?",
        assertion: { authenticatorData: b64u.enc(r.authenticatorData), clientDataJSON: b64u.enc(r.clientDataJSON), signature: b64u.enc(r.signature) } })) as Res);
    } finally { setBusy(false); }
  };
  return <button className={btn} disabled={busy} onClick={go}>{busy ? "Warte auf Passkey ..." : "Mit Passkey bestaetigen"}</button>;
}

/** Einmalige Einrichtung des Passkeys (Handy/Sicherheitsschluessel). */
function PasskeySetup() {
  const hostCtx = useHostContext();
  const { data, refresh } = usePluginData<PkStatus>("passkey-status", { userId: hostCtx.userId });
  const opts = usePluginAction("passkey-register-options");
  const reg = usePluginAction("passkey-register");
  const [msg, setMsg] = useState<string | null>(null);
  if (!data) return null;
  const setup = async () => {
    const o = (await opts({})) as any;
    if (!o.ok) return setMsg(fail(o.message ?? o.reason));
    try {
      const cred: any = await navigator.credentials.create({ publicKey: { challenge: b64u.dec(o.challenge), rp: { id: o.rpId, name: "ADC" }, user: { id: b64u.dec(o.userId), name: o.userName, displayName: o.userName },
        pubKeyCredParams: [{ type: "public-key", alg: -7 }], authenticatorSelection: { residentKey: "preferred", userVerification: "required" }, attestation: "none", timeout: 120000 } });
      const r = (await reg({ challenge: o.challenge, credentialId: b64u.enc(cred.rawId), publicKeySpki: b64u.enc(cred.response.getPublicKey()), clientDataJSON: b64u.enc(cred.response.clientDataJSON) })) as Res;
      setMsg(r.ok ? "OK: " + r.message : fail(r.message));
      if (r.ok) refresh();
    } catch (e: any) { setMsg("Abgebrochen: " + (e?.message ?? e)); }
  };
  return (
    <div className="rounded-md border p-3 space-y-2 text-sm">
      <strong>Passkey (Freigabe ohne Terminal)</strong>
      {data.registered ? (
        <>
          <div className="text-green-700">Eingerichtet. Freigeben und Aktivieren gehen jetzt mit einem Klick und Bestaetigung am Handy.</div>
          <div className="text-xs text-muted-foreground">Eintrag fuer approvers.json (nur oeffentliche Werte) und Fingerabdruck zum Vergleich mit dem Host:</div>
          <pre className="rounded bg-accent p-2 text-xs whitespace-pre-wrap break-all">{JSON.stringify({ credential_id: data.credentialId, spki: data.publicKeySpki })}</pre>
          <div className="text-xs font-mono break-all">{data.fingerprint}</div>
        </>
      ) : (
        <>
          <div className="text-muted-foreground">Noch nicht eingerichtet. Einmalig am Rechner unter http://localhost:3100 ausfuehren; im Browser den Passkey auf dem Handy waehlen (QR-Code) und dort per Fingerabdruck/PIN bestaetigen.</div>
          {wrongHost() && <div className="text-red-700">Du bist ueber {window.location.hostname} verbunden. Oeffne http://localhost:3100.</div>}
          <button className={btn} onClick={setup}>Passkey einrichten ...</button>
        </>
      )}
      {msg && <div className={msg.startsWith("OK") ? "text-green-700" : "text-red-700"}>{msg}</div>}
    </div>
  );
}

export const btn = "rounded-md border px-3 py-1 text-sm hover:bg-accent";
export const whenTs = when;
export { Badge as ClassBadge };
const signCmd = (id: string, hash: string) => `adc-core sign-approval --issue '${id}' --diff-hash '${hash}' --approver hakan --ttl-secs 900 --key-stdin < <deine-Schluesseldatei>`;

export function DecisionCard({ it, caps, done, initialMode }: { it: Item; caps: Caps; done: () => void; initialMode?: "none" | "approve" | "deny" }) {
  const approve = usePluginAction("approve");
  const deny = usePluginAction("deny");
  const [mode, setMode] = useState<"none" | "approve" | "deny">(initialMode ?? "none");
  const [text, setText] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const submit = async () => {
    const r = (mode === "approve"
      ? await approve({ issue_id: it.issue_id, diff_hash: it.diff_hash, token: text })
      : await deny({ issue_id: it.issue_id, diff_hash: it.diff_hash, reason: text })) as Res;
    setMsg(r.ok ? "OK: " + (r.message || "gespeichert") : fail(r.message));
    if (r.ok) { setMode("none"); setText(""); done(); }
  };
  return (
    <div className="rounded-md border p-3 space-y-2 text-sm">
      <div className="flex items-center gap-2">
        <span style={{ background: RISK[it.risk] ?? "#616161", color: "#fff", borderRadius: 4, padding: "1px 6px", fontSize: 12 }}>{RISK_TEXT[it.risk] ?? it.risk}</span>
        <strong>{it.action}</strong>
      </div>
      <div className="text-muted-foreground">Agent: {it.author} · Klasse <Badge c={it.class} /> · Tier {it.tier} · Policy: {it.policy} · {when(it.ts)}</div>
      <div className="text-muted-foreground">Anfrage <code>{it.issue_id}</code> · Kontext-Hash <code>{(it.context_sha256 ?? "-").slice(0, 16)}</code> · Aktions-Hash <code>{it.diff_hash.slice(0, 22)}</code></div>
      {mode === "none" && (
        <div className="flex gap-2">
          {caps.approve && <button className={btn} onClick={() => setMode("approve")}>Freigeben ...</button>}
          {caps.deny && <button className={btn} onClick={() => setMode("deny")}>Ablehnen ...</button>}
          {!caps.deny && <span className="text-xs text-muted-foreground">Nur lesen ({ROLE_TEXT[caps.role]})</span>}
        </div>
      )}
      {mode === "approve" && (
        <div className="space-y-2">
          <div>1. Auf deinem Rechner signieren (der Schluessel verlaesst ihn nie):</div>
          <pre className="rounded bg-accent p-2 text-xs whitespace-pre-wrap break-all">{signCmd(it.issue_id, it.diff_hash)}</pre>
          <div>2. Ausgegebenes Token hier einfuegen:</div>
          <textarea className="w-full rounded border p-2 font-mono text-xs" rows={4} value={text} onChange={(e) => setText(e.target.value)} />
          <div className="text-xs text-muted-foreground">Oder ohne Terminal:</div>
          <PasskeyButton req={{ kind: "approve", issue_id: it.issue_id, diff_hash: it.diff_hash }} reason="" onResult={(r) => { setMsg(r.ok ? "OK: " + (r.message || "gespeichert") : fail(r.message)); if (r.ok) { setMode("none"); setText(""); done(); } }} />
        </div>
      )}
      {mode === "deny" && (
        <div className="space-y-2">
          <div>Begruendung (Pflicht):</div>
          <input className="w-full rounded border p-2 text-sm" value={text} onChange={(e) => setText(e.target.value)} />
        </div>
      )}
      {mode !== "none" && (
        <div className="flex gap-2">
          <button className={btn} onClick={submit}>{mode === "approve" ? "Freigabe bestaetigen" : "Ablehnung bestaetigen"}</button>
          <button className={btn} onClick={() => { setMode("none"); setText(""); }}>Abbrechen</button>
        </div>
      )}
      {msg && <div className={msg.startsWith("OK") ? "text-green-700" : "text-red-700"}>{msg}</div>}
    </div>
  );
}

export function AdcDecisionsPage() {
  const hostCtx = useHostContext();
  const { data, loading, error, refresh } = usePluginData<Inbox>("inbox", { userId: hostCtx.userId });
  if (loading) return <div className="p-6 text-sm">Lade ...</div>;
  if (error || !data) return <div className="p-6 text-sm">Fehler: {error?.message}</div>;
  return (
    <main className="p-6 space-y-4 max-w-4xl">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">ADC Entscheidungen <span className="text-sm font-normal text-muted-foreground">({data.pending.length} offen)</span></h1>
        <button onClick={refresh} className={btn}>Aktualisieren</button>
      </div>
      {data.pending.length === 0 && <div className="rounded-md border p-3 text-sm">Nichts offen.</div>}
      {data.pending.map((it) => <DecisionCard key={it.issue_id + it.diff_hash} it={it} caps={data.caps} done={refresh} />)}
      {data.attempts.length > 0 && (
        <>
          <h2 className="text-sm font-semibold">Abgewiesene Freigabe-Versuche</h2>
          <table className="w-full border-collapse"><thead><tr>{["Zeit", "Anfrage", "Grund", "Akteur"].map((h) => <Th key={h}>{h}</Th>)}</tr></thead>
            <tbody>{data.attempts.map((a, i) => (<tr key={i}><Td>{when(a.ts)}</Td><Td mono>{a.issue_id}</Td><Td>{a.reason}</Td><Td>{a.actor}</Td></tr>))}</tbody></table>
        </>
      )}
      <h2 className="text-sm font-semibold">Entschieden</h2>
      <table className="w-full border-collapse"><thead><tr>{["Zeit", "Aktion", "Agent", "Entscheidung", "von", "Grund"].map((h) => <Th key={h}>{h}</Th>)}</tr></thead>
        <tbody>{data.decided.map((d) => (<tr key={d.issue_id + d.diff_hash}><Td>{when(d.decided_ts ?? d.ts)}</Td><Td>{d.action}</Td><Td>{d.author}</Td><Td>{d.status}</Td><Td>{d.decided_by ?? "-"}</Td><Td>{d.reason ?? "-"}</Td></tr>))}</tbody></table>
    </main>
  );
}

type LastRun = { ts: number; status: string; data_class: string | null; tier: string | null; model: string | null };
type Ag = { id: string; name: string; status: string; runs_24h?: number; failed_24h?: number; last_run?: LastRun | null };
type Ctl = { caps: Caps; agents: Ag[]; actions: { ts: number; actor: string; payload: Record<string, any> }[]; canWrite: boolean };

type ResumeRq = { issue_id: string; diff_hash: string };
/** Fortsetzen braucht eine Anfrage in der Kette; sie entsteht beim Oeffnen des Dialogs. */
function useResumeRequest(agentId: string, onError: (msg: string) => void) {
  const file = usePluginAction("resume-request");
  const [rq, setRq] = useState<ResumeRq | null>(null);
  const start = async () => {
    setRq(null);
    const r = (await file({ agentId })) as Res & ResumeRq;
    if (r.ok) setRq({ issue_id: r.issue_id, diff_hash: r.diff_hash });
    else onError(fail(r.message));
  };
  return { rq, start };
}

function AgentRow({ a, caps, done }: { a: Ag; caps: Caps; done: () => void }) {
  const pause = usePluginAction("agent-pause");
  const resume = usePluginAction("agent-resume");
  const [open, setOpen] = useState<"none" | "pause" | "resume">("none");
  const [reason, setReason] = useState("");
  const [token, setToken] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const { rq, start } = useResumeRequest(a.id, setMsg);
  const go = async () => {
    const r = (open === "pause" ? await pause({ agentId: a.id, reason }) : await resume({ agentId: a.id, reason, token, ...rq })) as Res;
    setMsg(r.ok ? "OK: " + r.message : fail(r.message));
    if (r.ok) { setOpen("none"); setReason(""); setToken(""); done(); }
  };
  return (
    <>
      <tr>
        <Td>{a.name}</Td><Td>{a.status}</Td>
        <Td>
          {a.status !== "paused" && caps.pause && <button className={btn} onClick={() => setOpen("pause")}>Pausieren ...</button>}
          {a.status === "paused" && caps.resume && <button className={btn} onClick={() => { setOpen("resume"); setMsg(null); start(); }}>Fortsetzen ...</button>}
        </Td>
      </tr>
      {(open !== "none" || msg) && (
        <tr><td colSpan={3} className="px-2 py-2 border-b space-y-2 text-sm">
          {open !== "none" && (
            <>
              <div>{open === "pause" ? "Agent pausieren" : "Agent fortsetzen (risikoerhoehend: braucht dein signiertes Token)"} - Begruendung (Pflicht):</div>
              <input className="w-full rounded border p-2" value={reason} onChange={(e) => setReason(e.target.value)} />
              {open === "resume" && (
                <>
                  <pre className="rounded bg-accent p-2 text-xs whitespace-pre-wrap break-all">{rq ? signCmd(rq.issue_id, rq.diff_hash) : "Anfrage wird angelegt ..."}</pre>
                  <textarea className="w-full rounded border p-2 font-mono text-xs" rows={3} placeholder="Token" value={token} onChange={(e) => setToken(e.target.value)} />
                  <div className="text-xs text-muted-foreground">Oder ohne Terminal:</div>
                  {rq && <PasskeyButton req={{ kind: "resume", ...rq }} reason={reason} onResult={(r) => { setMsg(r.ok ? "OK: " + r.message : fail(r.message)); if (r.ok) { setOpen("none"); setReason(""); setToken(""); done(); } }} />}
                </>
              )}
              <div className="flex gap-2"><button className={btn} onClick={go}>Bestaetigen</button><button className={btn} onClick={() => setOpen("none")}>Abbrechen</button></div>
            </>
          )}
          {msg && <div className={msg.startsWith("OK") ? "text-green-700" : "text-red-700"}>{msg}</div>}
        </td></tr>
      )}
    </>
  );
}

export function AdcControlPage() {
  const ctx = useHostContext();
  const { data, loading, error, refresh } = usePluginData<Ctl>("agents", { companyId: ctx.companyId, userId: ctx.userId });
  const kill = usePluginAction("kill-switch");
  const [ks, setKs] = useState(false);
  const [reason, setReason] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  if (loading) return <div className="p-6 text-sm">Lade ...</div>;
  if (error || !data) return <div className="p-6 text-sm">Fehler: {error?.message}</div>;
  const goKill = async () => {
    const r = (await kill({ reason })) as Res;
    setMsg(r.ok ? "OK: " + r.message : fail(r.message));
    if (r.ok) { setKs(false); setReason(""); refresh(); }
  };
  return (
    <main className="p-6 space-y-4 max-w-4xl">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">ADC Steuerung</h1>
        <button onClick={refresh} className={btn}>Aktualisieren</button>
      </div>
      <div className="rounded-md border p-3 text-sm">Deine Rolle: <strong>{ROLE_TEXT[data.caps.role]}</strong>{!data.canWrite && data.caps.role === "viewer" ? ". Fuer Aktionen braucht dein Konto die Rolle Operator oder Admin (Plugin-Konfiguration, Admin fragen)." : ""}</div>
      {data.caps.passkey && <PasskeySetup />}
      <div className="rounded-md border p-3 space-y-2" style={{ borderColor: "#c62828" }}>
        <strong style={{ color: "#c62828" }}>Kill-Switch</strong> <span className="text-sm text-muted-foreground">pausiert alle laufenden Agenten sofort (Fortsetzen nur einzeln mit signiertem Token).</span>
        {!ks && data.caps.killSwitch && <div><button className={btn} style={{ borderColor: "#c62828", color: "#c62828" }} onClick={() => setKs(true)}>Kill-Switch ausloesen ...</button></div>}
        {ks && (<div className="space-y-2"><div>Begruendung (Pflicht):</div><input className="w-full rounded border p-2 text-sm" value={reason} onChange={(e) => setReason(e.target.value)} />
          <div className="flex gap-2"><button className={btn} style={{ background: "#c62828", color: "#fff" }} onClick={goKill}>Alle Agenten pausieren</button><button className={btn} onClick={() => setKs(false)}>Abbrechen</button></div></div>)}
        {msg && <div className={msg.startsWith("OK") ? "text-green-700" : "text-red-700"}>{msg}</div>}
      </div>
      <h2 className="text-sm font-semibold">Agenten</h2>
      <table className="w-full border-collapse"><thead><tr>{["Agent", "Status", "Aktion"].map((h) => <Th key={h}>{h}</Th>)}</tr></thead>
        <tbody>{data.agents.map((a) => <AgentRow key={a.id} a={a} caps={data.caps} done={refresh} />)}</tbody></table>
      <h2 className="text-sm font-semibold">Letzte Steueraktionen</h2>
      <table className="w-full border-collapse"><thead><tr>{["Zeit", "Akteur", "Aktion", "Agent", "Begruendung"].map((h) => <Th key={h}>{h}</Th>)}</tr></thead>
        <tbody>{data.actions.map((e, i) => (<tr key={i}><Td>{when(e.ts)}</Td><Td>{e.actor}</Td><Td>{String(e.payload.action)}</Td><Td mono>{String(e.payload.agent_id ?? e.payload.agents ?? "-").slice(0, 8)}</Td><Td>{String(e.payload.reason ?? "")}</Td></tr>))}</tbody></table>
    </main>
  );
}

export function AdcAgentsSidebarLink(_p: PluginSidebarProps) { return <SideLink to="/adc-agents" label="ADC Agenten" />; }

const AMPEL = (a: Ag) => {
  if (a.status === "paused") return { c: "#757575", t: "pausiert" };
  if (a.status === "terminated" || a.status === "error" || a.last_run?.status === "fehlgeschlagen") return { c: "#c62828", t: a.status === "terminated" ? "beendet" : "Fehler" };
  if (a.status === "running" || a.last_run?.status === "laeuft") return { c: "#1565c0", t: "aktiv" };
  return { c: "#2e7d32", t: "bereit" };
};

function AgentCard({ a, caps, done }: { a: Ag; caps: Caps; done: () => void }) {
  const pause = usePluginAction("agent-pause");
  const resume = usePluginAction("agent-resume");
  const [open, setOpen] = useState<"none" | "pause" | "resume">("none");
  const [reason, setReason] = useState("");
  const [token, setToken] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const am = AMPEL(a);
  const { rq, start } = useResumeRequest(a.id, setMsg);
  const go = async () => {
    const r = (open === "pause" ? await pause({ agentId: a.id, reason }) : await resume({ agentId: a.id, reason, token, ...rq })) as Res;
    setMsg(r.ok ? "OK: " + r.message : fail(r.message));
    if (r.ok) { setOpen("none"); setReason(""); setToken(""); done(); }
  };
  return (
    <div className="rounded-md border p-3 space-y-2">
      <div className="flex items-center justify-between">
        <strong>{a.name}</strong>
        <span className="text-xs" style={{ color: am.c }}>&#9679; {am.t}</span>
      </div>
      <div className="text-xs text-muted-foreground">
        {a.last_run ? <>Letzter Lauf: {when(a.last_run.ts)} ({a.last_run.status})</> : "Noch kein Lauf in der Kette"}
      </div>
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span>Laeufe 24 h: {a.runs_24h ?? 0}</span>
        <span style={{ color: (a.failed_24h ?? 0) > 0 ? "#c62828" : undefined }}>Fehler: {a.failed_24h ?? 0}</span>
        {a.last_run?.data_class && <Badge c={a.last_run.data_class} />}
        {a.last_run?.tier && <span>{a.last_run.tier}</span>}
        {a.last_run?.model && <span className="font-mono">{a.last_run.model}</span>}
      </div>
      {open === "none" && (caps.pause || caps.resume) && (
        <div>
          {a.status !== "paused" && caps.pause && <button className={btn} onClick={() => { setOpen("pause"); setMsg(null); }}>Deaktivieren ...</button>}
          {a.status === "paused" && caps.resume && <button className={btn} onClick={() => { setOpen("resume"); setMsg(null); start(); }}>Aktivieren ...</button>}
        </div>
      )}
      {open !== "none" && (
        <div className="space-y-2 text-sm">
          <div>{open === "pause" ? "Agent deaktivieren (pausieren)" : "Agent aktivieren (risikoerhoehend: braucht dein signiertes Token)"} - Begruendung (Pflicht):</div>
          <input className="w-full rounded border p-2" value={reason} onChange={(e) => setReason(e.target.value)} />
          {open === "resume" && (
            <>
              <pre className="rounded bg-accent p-2 text-xs whitespace-pre-wrap break-all">{rq ? signCmd(rq.issue_id, rq.diff_hash) : "Anfrage wird angelegt ..."}</pre>
              <textarea className="w-full rounded border p-2 font-mono text-xs" rows={3} placeholder="Token" value={token} onChange={(e) => setToken(e.target.value)} />
              <div className="text-xs text-muted-foreground">Oder ohne Terminal:</div>
              {rq && <PasskeyButton req={{ kind: "resume", ...rq }} reason={reason} onResult={(r) => { setMsg(r.ok ? "OK: " + r.message : fail(r.message)); if (r.ok) { setOpen("none"); setReason(""); setToken(""); done(); } }} />}
            </>
          )}
          <div className="flex gap-2"><button className={btn} onClick={go}>Bestaetigen</button><button className={btn} onClick={() => setOpen("none")}>Abbrechen</button></div>
        </div>
      )}
      {msg && <div className={`text-sm ${msg.startsWith("OK") ? "text-green-700" : "text-red-700"}`}>{msg}</div>}
    </div>
  );
}

export function AdcAgentsPage() {
  const ctx = useHostContext();
  const { data, loading, error, refresh } = usePluginData<Ctl>("agents", { companyId: ctx.companyId, userId: ctx.userId });
  const [view, setView] = useState<"karten" | "liste">("karten");
  const [filter, setFilter] = useState<"alle" | "aktiv" | "pausiert" | "fehler">("alle");
  if (loading) return <div className="p-6 text-sm">Lade ...</div>;
  if (error || !data) return <div className="p-6 text-sm">Fehler: {error?.message}</div>;
  const kind = (a: Ag) => (a.status === "paused" ? "pausiert" : AMPEL(a).t === "Fehler" ? "fehler" : "aktiv");
  const count = (k: string) => data.agents.filter((a) => kind(a) === k).length;
  const shown = data.agents.filter((a) => filter === "alle" || kind(a) === filter);
  return (
    <main className="p-6 space-y-4 max-w-5xl">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">ADC Agenten</h1>
        <div className="flex gap-2">
          <button className={btn} onClick={() => setView(view === "karten" ? "liste" : "karten")}>{view === "karten" ? "Liste" : "Karten"}</button>
          <button className={btn} onClick={refresh}>Aktualisieren</button>
        </div>
      </div>
      <div className="flex flex-wrap gap-2 text-sm">
        {(["alle", "aktiv", "pausiert", "fehler"] as const).map((f) => (
          <button key={f} className={btn} style={filter === f ? { background: "var(--accent, #eee)" } : undefined} onClick={() => setFilter(f)}>
            {f}{f === "alle" ? ` (${data.agents.length})` : ` (${count(f)})`}
          </button>
        ))}
      </div>
      <div className="rounded-md border p-3 text-sm">Deine Rolle: <strong>{ROLE_TEXT[data.caps.role]}</strong>{!data.canWrite && data.caps.role === "viewer" ? ". Fuer Aktionen braucht dein Konto die Rolle Operator oder Admin (Plugin-Konfiguration, Admin fragen)." : ""}</div>
      {view === "karten" ? (
        <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))" }}>
          {shown.map((a) => <AgentCard key={a.id} a={a} caps={data.caps} done={refresh} />)}
        </div>
      ) : (
        <table className="w-full border-collapse"><thead><tr>{["Agent", "Status", "Laeufe 24 h", "Fehler", "Letzter Lauf", "Klasse"].map((h) => <Th key={h}>{h}</Th>)}</tr></thead>
          <tbody>{shown.map((a) => (<tr key={a.id}><Td>{a.name}</Td><Td><span style={{ color: AMPEL(a).c }}>&#9679; {AMPEL(a).t}</span></Td><Td>{a.runs_24h ?? 0}</Td><Td>{a.failed_24h ?? 0}</Td><Td>{a.last_run ? when(a.last_run.ts) : "-"}</Td><Td>{a.last_run?.data_class ?? "-"}</Td></tr>))}</tbody></table>
      )}
      <p className="text-xs text-muted-foreground">Jede Aktion erzeugt einen signierten Audit-Eintrag (control_action). Kill-Switch und Verlauf: ADC Steuerung.</p>
    </main>
  );
}

export function AdcBrainSidebarLink(_p: PluginSidebarProps) { return <SideLink to="/adc-brain" label="ADC Second Brain" />; }

type BrainRep = { indexed: number; unchanged: number; removed: number; skipped: { path: string; reason: string }[]; flagged: { path: string; flag: string }[] };
type Brain = {
  index: string; available: boolean; error: string | null;
  status: { notes: number; chunks: number; by_class: Record<string, number>; last_run: { ts: number; report: BrainRep } | null } | null;
  searches_24h: number; reads_24h: number; denied_24h: Record<string, number>; forgets_24h: number;
  recent: { ts: number; tool: string; decision: string; reason: string | null; hits: number | null; run_id: string | null }[];
};
const SKIP_TEXT: Record<string, string> = {
  frontmatter_missing: "Frontmatter fehlt", class_invalid: "Datenklasse fehlt/ungueltig", class_secret_forbidden: "Klasse Secret ist im Vault verboten",
  field_missing: "Pflichtfeld fehlt (owner/source/updated)", secret_detected: "Secret im Text gefunden",
};

/** Second Brain (nur lesend): Indexstand, Zugriffe der Agenten, blockierte Zugriffe, uebersprungene und auffaellige Notizen. */
export function AdcBrainPage() {
  const ctx = useHostContext();
  const { data, loading, error, refresh } = usePluginData<Brain>("brain", { companyId: ctx.companyId });
  if (loading) return <div className="p-6 text-sm">Lade ...</div>;
  if (error || !data) return <div className="p-6 text-sm">Fehler: {error?.message}</div>;
  const st = data.status;
  const rep = st?.last_run?.report;
  const deniedTotal = Object.values(data.denied_24h).reduce((a, b) => a + b, 0);
  return (
    <main className="p-6 space-y-4 max-w-5xl">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold">ADC Second Brain</h1>
        <button onClick={refresh} className={btn}>Aktualisieren</button>
      </div>
      {!data.available && <div className="rounded-md border p-3 text-sm">Kein Index gefunden ({data.index}). Zuerst indexieren: <code>adc-core brain-index ...</code>. {data.error}</div>}
      {st && (
        <>
          <div className="grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(190px, 1fr))" }}>
            <div className="rounded-md border p-3"><div className="text-2xl font-semibold">{st.notes}</div><div className="text-xs text-muted-foreground">Notizen im Index ({st.chunks} Abschnitte)</div></div>
            <div className="rounded-md border p-3"><div className="text-2xl font-semibold">{data.searches_24h + data.reads_24h}</div><div className="text-xs text-muted-foreground">Zugriffe 24 h ({data.searches_24h} Suchen, {data.reads_24h} Lesen)</div></div>
            <div className="rounded-md border p-3"><div className="text-2xl font-semibold" style={{ color: deniedTotal ? "#c62828" : undefined }}>{deniedTotal}</div><div className="text-xs text-muted-foreground">Blockierte Zugriffe 24 h</div></div>
            <div className="rounded-md border p-3"><div className="text-2xl font-semibold">{rep ? rep.skipped.length + rep.flagged.length : 0}</div><div className="text-xs text-muted-foreground">Uebersprungen/auffaellig (letzter Lauf)</div></div>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-sm">Klassen: {Object.entries(st.by_class).map(([c, n]) => <span key={c}><Badge c={c} /> {n}</span>)}</div>
          <div className="text-xs text-muted-foreground">Letzter Index-Lauf: {st.last_run ? when(st.last_run.ts * 1000) : "-"}{rep ? ` · neu ${rep.indexed}, unveraendert ${rep.unchanged}, entfernt ${rep.removed}` : ""}</div>
          {Object.keys(data.denied_24h).length > 0 && <div className="text-sm">Ablehnungsgruende: {Object.entries(data.denied_24h).map(([r, n]) => `${r} (${n})`).join(", ")}</div>}
          {rep && rep.skipped.length + rep.flagged.length > 0 && (
            <>
              <h2 className="text-sm font-semibold">Auffaelligkeiten im Vault</h2>
              <table className="w-full border-collapse"><thead><tr>{["Notiz", "Befund"].map((h) => <Th key={h}>{h}</Th>)}</tr></thead>
                <tbody>
                  {rep.flagged.map((f) => <tr key={"f" + f.path}><Td mono>{f.path}</Td><Td>Prompt-Injection-Formulierung (auf Restricted angehoben)</Td></tr>)}
                  {rep.skipped.map((f) => <tr key={"s" + f.path}><Td mono>{f.path}</Td><Td>{SKIP_TEXT[f.reason] ?? f.reason} (nicht indexiert)</Td></tr>)}
                </tbody></table>
            </>
          )}
        </>
      )}
      <h2 className="text-sm font-semibold">Letzte Zugriffe</h2>
      <table className="w-full border-collapse"><thead><tr>{["Zeit", "Tool", "Entscheidung", "Grund/Treffer", "Lauf"].map((h) => <Th key={h}>{h}</Th>)}</tr></thead>
        <tbody>{data.recent.map((r, i) => (<tr key={i}><Td>{when(r.ts)}</Td><Td>{r.tool}</Td><Td><span style={{ color: r.decision === "deny" ? "#c62828" : "#2e7d32" }}>{r.decision === "deny" ? "abgelehnt" : "erlaubt"}</span></Td><Td>{r.reason ?? (r.hits !== null ? `${r.hits} Treffer` : "-")}</Td><Td mono>{r.run_id ?? "-"}</Td></tr>))}</tbody></table>
      <p className="text-xs text-muted-foreground">Nur lesend. Die Audit-Eintraege enthalten nur Hashes; Notizinhalte sehen Agenten ausschliesslich ueber den Broker bis zu ihrer Klassengrenze.</p>
    </main>
  );
}
export { AdcBoardPage, AdcBoardSidebarLink } from "./board.js";
export { AdcChatPage, AdcChatSidebarLink } from "./chat.js";
