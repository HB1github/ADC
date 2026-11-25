"""Assistent-Bruecke fuer die Chat-Seite (P0.5, Plan Par. 7).

Nimmt eine Nachricht, klassifiziert sie ueber `adc-core classify`, legt eine
Aufgabe an (Zustand in `tools/task_store.py`) und fuehrt die Schritte aus, die
der read-only MCP-Server kann. Alles andere bleibt ausdruecklich offen: der
Entwurf braucht ein Modell, die Freigabe braucht einen Menschen mit Passkey.

Kein Modellaufruf, kein Audio. Was hier fehlt, wird als `needs` gemeldet statt
erfunden.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import speech_preprocess as speech
import speech_redact as redact
import task_runner as runner
import task_state as ts
import task_store as st

MAX_TASK_ID_TRIES = 20


class AssistantError(RuntimeError):
    pass


@dataclass
class Reply:
    ok: bool
    task_id: str | None
    state: str | None
    text: str
    cls: str | None = None
    class_reason: str | None = None
    reason: str | None = None
    needs: str | None = None
    hits: int | None = None
    step: int | None = None
    sources: list[str] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


SOURCE_RE = re.compile(r"^\[([A-Za-z]+)\]\s+(\S+?)#(.*?)\s+\(score")


def sources(text: str, limit: int = 3) -> list[str]:
    """Quellzeilen aus dem Suchtext des MCP-Servers (`[Klasse] pfad#abschnitt (score ...)`).

    Nur Kopfzeilen, kein Fliesstext: der Nutzer sieht, worauf sich eine Antwort stuetzt, ohne dass
    fremder Notizinhalt in die Antwort kopiert wird. Unbekanntes Format wird uebersprungen.
    """
    out: list[str] = []
    for block in text.split("\n\n"):
        head = block.strip().splitlines()[0] if block.strip() else ""
        m = SOURCE_RE.match(head)
        if not m:
            continue
        out.append(f"{m.group(1)} · {m.group(2)}#{m.group(3)}")
        if len(out) >= limit:
            break
    return out


def find_open_task(store: st.Store, text: str, cls: str) -> st.Summary | None:
    """Offene Aufgabe mit demselben Wortlaut finden.

    Dieselbe Frage zweimal stellen ist meistens ein Nachfassen, kein zweiter Auftrag. Ohne diese
    Suche legt jeder Klick eine neue Aufgabe an und die Liste fuellt sich mit Dubletten. Bewusst
    *nur* bei identischem Ziel und identischer Klasse: ein anderer Wortlaut bleibt ein neuer Auftrag.
    """
    goal = text[:300]
    for row in store.list():
        if row.goal == goal and row.cls == cls and row.state not in ("done", "aborted") and row.open_steps:
            return row
    return None


def clean_task_id(text: str, store: st.Store) -> str:
    """Stabile, kollisionsfreie ID aus einer Nachricht (ohne Nutzerdaten im Dateinamen)."""
    import hashlib
    import time

    base = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    for i in range(MAX_TASK_ID_TRIES):
        candidate = f"t-{time.strftime('%Y%m%d')}-{base}" + (f"-{i}" if i else "")
        try:
            if not (store.root / candidate).exists():
                return candidate
        except OSError:
            break
    raise AssistantError("task_id_not_assignable")


# Was der Assistent wirklich kann - statisch, aus der Werkzeug-Registry, ohne Vault-Inhalt.
# Metafragen ("was kannst du?") werden hiermit beantwortet, bevor klassifiziert wird: die
# Antwort enthaelt keine Daten, und das Klassenmodell stufte genau diese kurzen Fragen
# wiederholt als "model_uncertain" -> Restricted ein, sodass der Einstieg scheiterte.
_CAN_DO = (
    "Ich arbeite lesend im Second Brain und im Broker. Konkret:\n"
    "- im Wissen suchen und Stellen lesen (Prozesse, Rollen, Produkte, Entscheidungen)\n"
    "- Aufgaben anlegen, Schritte ausfuehren und den Stand halten (Fortsetzen, Abbrechen)\n"
    "- Datenklasse bestimmen und Grenzen einhalten (Internal ist meine Standardgrenze)\n"
    "- Agenten, Laeufe und Rollen anzeigen, Audit-Kette pruefen\n"
    "- Themen fuer einen Menschen vorbereiten: Freigaben gibt es nur per Passkey oder Token, nie hier\n"
    "Was ich nicht tue: freigeben, Secrets ausgeben, ohne Quellen antworten."
)

_CAPABILITY_PATTERNS = (
    "was kannst du", "was koennen sie", "was kann ich hier", "was kann ich mit dir",
    "welche aufgaben kannst du", "welche moeglichkeiten", "was ist hier moeglich",
    "wie funktionierst du", "wofuer bist du da", "was machst du", "hilfe", "help",
    "was weisst du ueber dich", "wer bist du",
)


def capability_question(msg: str) -> bool:
    """Nur echte Metafragen. Bewusst eng: eine Sachfrage darf hier nicht haengenbleiben."""
    f = " ".join(msg.lower().replace("\u00e4", "ae").replace("\u00f6", "oe")
                 .replace("\u00fc", "ue").replace("\u00df", "ss").split())
    f = f.strip(" ?!.")
    if len(f) > 60:
        return False
    # "hilfe" allein oder als Kurzform; laengere Saetze mit "hilfe" sind Sachfragen.
    if f in ("hilfe", "help"):
        return True
    return any(p in f for p in _CAPABILITY_PATTERNS if p not in ("hilfe", "help"))


def say(
    store: st.Store,
    client: runner.McpClient | None,
    text: str,
    *,
    classify: Callable[[str], tuple[str, str | None]],
    role: str = "assistant",
    max_class: str = "Internal",
    task_id: str | None = None,
    spoken: bool = False,
    run_steps: bool = True,
    new_task: bool = False,
) -> Reply:
    """Eine Nachricht verarbeiten. Klassengrenze und Secret-Sperre kommen vor allem anderen."""
    raw = text if isinstance(text, str) else ""
    msg = speech.prepare(raw) if spoken else raw.strip()
    if not msg:
        return Reply(ok=False, task_id=task_id, state=None, text="Leere Nachricht.", reason="empty")

    leak = redact.redact(msg)
    if leak.blocked:
        return Reply(ok=False, task_id=task_id, state=None, reason="secret_in_input",
                     text="Der Text enthaelt Zugangsdaten. Ich verarbeite ihn nicht und lege ihn nicht ab.")

    if capability_question(msg):
        return Reply(ok=True, task_id=None, state=None, cls="Public", class_reason="capability",
                     text=_CAN_DO)

    try:
        cls, why = classify(msg)
    except (AssistantError, subprocess.SubprocessError, OSError, ValueError, KeyError) as e:
        return Reply(ok=False, task_id=task_id, state=None, reason=f"classify_failed:{e}",
                     text="Datenklasse nicht bestimmbar – ich arbeite nicht ohne Klassengrenze.")
    if ts.rank(cls) > ts.rank(max_class):
        return Reply(ok=False, task_id=task_id, state=None, cls=cls, class_reason=why,
                     reason="class_exceeds_role",
                     text=f"Das ist {cls}, meine Grenze ist {max_class}. Bitte ueber einen Menschen mit Freigabe.")

    if client is None and run_steps:
        return Reply(ok=False, task_id=task_id, state=None, cls=cls, class_reason=why,
                     reason="broker_unconfigured",
                     text="Second Brain ist nicht angeschlossen – ich suche nicht im Nichts.")

    if task_id:
        try:
            task = store.load(task_id)
        except st.StoreError:
            return Reply(ok=False, task_id=task_id, state=None, reason="task_unknown",
                         text=f"Auftrag {task_id} kenne ich nicht.")
        store.append_event(task_id, "user_said", {"text": msg[:2000]})
        if task.state in ("done", "aborted"):
            return Reply(ok=False, task_id=task_id, state=task.state, cls=task.cls,
                         reason=f"task_{task.state}", text=f"Auftrag ist {task.state}.")
        return _run(store, client, task, role=role, run_steps=run_steps)

    if not new_task:
        open_task = find_open_task(store, msg, cls)
        if open_task is not None:
            store.append_event(open_task.task_id, "user_said", {"text": msg[:2000], "resumed": True})
            return _run(store, client, store.load(open_task.task_id), role=role,
                        run_steps=run_steps, class_reason=why)

    tid = clean_task_id(msg, store)
    task = ts.Task.from_dict({
        "task_id": tid,
        "goal": msg[:300],
        "role": role,
        "class": cls,
        "steps": [
            {"n": 1, "kind": "retrieve", "status": "open", "note": msg[:1000]},
            {"n": 2, "kind": "draft", "status": "open"},
        ],
        "artifacts": [],
    })
    store.create(task)
    store.append_event(tid, "user_said", {"text": msg[:2000], "class": cls, "class_reason": why})
    return _run(store, client, task, role=role, run_steps=run_steps, class_reason=why)


def _run(
    store: st.Store,
    client: runner.McpClient | None,
    task: ts.Task,
    *,
    role: str,
    run_steps: bool,
    class_reason: str | None = None,
) -> Reply:
    if not run_steps:
        return Reply(ok=True, task_id=task.task_id, state=task.state, cls=task.cls,
                     class_reason=class_reason, text="Auftrag angelegt.", needs="steps")
    if client is None:
        return Reply(ok=False, task_id=task.task_id, state=task.state, cls=task.cls,
                     reason="broker_unconfigured",
                     text="Second Brain ist nicht angeschlossen – ich suche nicht im Nichts.")
    report: dict[str, Any] = {}
    found = ""
    try:
        reports = runner.run_until_blocked(store, client, task.task_id)
        report = reports[-1] if reports else {}
        found = next((str(r["text"]) for r in reversed(reports) if r.get("text")), "")
    except (runner.McpError, ts.TaskError, st.StoreError) as e:
        return Reply(ok=False, task_id=task.task_id, state=task.state, cls=task.cls,
                     reason=str(e), text=f"Schritt fehlgeschlagen: {e}")
    loaded = store.load(task.task_id)
    hits = next((s.hits for s in loaded.steps if s.hits is not None), None)
    needs = {"needs_model": "model", "hitl": "hitl"}.get(str(report.get("reason")), report.get("reason"))
    src = sources(found)
    reply_text = _reply_text(loaded, report, hits, needs, src)
    if needs == "model" and found:
        formulated = draft(f"Ziel des Auftrags: {loaded.goal}", found, loaded.cls)
        if formulated:
            # Der Entwurf ist ein Vorschlag, keine Freigabe; die Grundlage steht darunter.
            reply_text = formulated + (f"\nQuellen: {'; '.join(src)}" if src else "")
    aborted = loaded.state == "aborted"
    return Reply(ok=not aborted, task_id=loaded.task_id, state=loaded.state, cls=loaded.cls,
                 class_reason=class_reason, needs=needs, hits=hits,
                 step=report.get("step"), text=reply_text, sources=src or None,
                 reason=loaded.abort_reason if aborted else report.get("reason"))


_ALLOWED_OLLAMA = ("http://10.0.2.100:11434",)


def draft(question: str, found: str, cls: str) -> str | None:
    """Antwort aus den gefundenen Auszuegen formulieren, lokal und ohne Cloud.

    Nur die Treffer sind die Grundlage; das Modell darf nichts hinzuerfinden. Reicht die
    Grundlage nicht, sagt es das. Ist kein Modell konfiguriert oder schlaegt der Aufruf
    fehl, gibt es `None` - der Aufrufer bleibt dann bei der ehrlichen Meldung statt zu raten.

    Die Auszuege liegen bereits unter der Klassengrenze (sonst waere vorher abgebrochen).
    Das Ergebnis laeuft durch die Ausgabe-Redaktion, damit ein schwaches Modell keine
    Zugangsdaten aus den Notizen zurueckholt.
    """
    url = os.environ.get("ADC_OLLAMA_URL")
    if not url or url.rstrip("/") not in _ALLOWED_OLLAMA:
        return None
    if not found.strip():
        return None
    model = os.environ.get("ADC_OLLAMA_MODEL", "gemma4:e4b")
    prompt = (
        "Du bist ein interner Assistent. Antworte NUR aus den Auszuegen unten. "
        "Erfinde nichts; steht die Antwort nicht in den Auszuegen, sage genau das. "
        "Antworte auf Deutsch, hoechstens fuenf Saetze, ohne Aufzaehlung, ohne Vorrede.\n\n"
        f"Frage: {question}\n\nAuszuege:\n{found[:6000]}\n\nAntwort:"
    )
    body = json.dumps({
        "model": model, "prompt": prompt, "stream": False,
        # gemma4:e4b denkt erst: mit zu wenig num_predict bleibt `response` leer
        # (done_reason "length") und das Denken steht in einem eigenen Feld. 512 gibt Luft.
        "options": {"num_predict": 512, "temperature": 0.1, "seed": 0},
    }).encode("utf-8")
    try:
        req = urllib.request.Request(
            url.rstrip("/") + "/api/generate", data=body,
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except (urllib.error.URLError, OSError, ValueError, TimeoutError):
        return None
    text = " ".join(str(data.get("response", "")).split())
    if not text:
        return None  # nur Denken, keine Antwort: lieber schweigen als raten
    r = redact.redact(text)
    if r.blocked:
        return None
    return text


def _reply_text(
    task: ts.Task,
    report: dict[str, Any],
    hits: int | None,
    needs: str | None,
    src: list[str] | None = None,
) -> str:
    if report.get("done") and task.state == "done":
        return "Auftrag abgeschlossen. Ergebnis liegt als Artefakt vor."
    if task.state == "aborted":
        return f"Auftrag abgebrochen: {task.abort_reason}"
    if needs == "model":
        head = f"{hits} Treffer im Second Brain." if hits else "Grundlage gesucht."
        text = f"{head} Der Entwurf braucht das Modell – dieser Lauf rechnet nicht."
        return f"{text}\nQuellen: {'; '.join(src)}" if src else text
    if needs == "hitl":
        return "Entwurf fertig, wartet auf Freigabe (Passkey oder signierter Token)."
    return f"Schritt {report.get('step')} erledigt."


# -- Umgebung -------------------------------------------------------------

def server_path() -> Path | None:
    """Ort des MCP-Servers: explizit gesetzt, neben dem Assistenten oder im Repo-Layout."""
    here = Path(__file__).resolve()
    for c in (
        Path(os.environ["ADC_MCP_SERVER"]) if os.environ.get("ADC_MCP_SERVER") else None,
        here.parent / "adc_mcp_server.py",
        here.parents[1] / "infrastructure" / "vm" / "adc_mcp_server.py",
    ):
        if c and c.is_file():
            return c
    return None


def env_client() -> runner.McpClient | None:
    if not os.environ.get("ADC_BRAIN_SOCKET") or not os.environ.get("ADC_MCP_ROLE"):
        return None
    script = server_path()
    if script is None:
        return None
    return runner.McpClient([sys.executable, str(script)])


def env_classify(text: str) -> tuple[str, str | None]:
    db, key = os.environ.get("ADC_AUDIT_DB"), os.environ.get("ADC_AUDIT_KEY_FILE")
    if not db or not key:
        raise AssistantError("classify_unavailable")
    core = os.environ.get("ADC_CORE_BIN", "adc-core")
    p = subprocess.run(
        [core, "classify", "--db", db, "--audit-key-file", key,
         "--actor", f"agent:{os.environ.get('ADC_MCP_ROLE', 'assistant')}",
         "--run-id", os.environ.get("ADC_MCP_RUN_ID", f"assistant-{os.getpid()}")],
        input=text, capture_output=True, text=True, timeout=300, check=False,
    )
    if p.returncode != 0:
        raise AssistantError("classify_failed")
    out = json.loads(p.stdout.strip().splitlines()[-1])
    return out["class"], out.get("reason")


def main(argv: list[str]) -> int:
    op = argv[1] if len(argv) > 1 else "say"
    req = json.loads(sys.stdin.read() or "{}")
    store = st.Store(os.environ.get("ADC_SESSIONS_DIR", str(Path.home() / ".adc" / "sessions")))
    if op == "tasks":
        print(json.dumps({"tasks": [s.__dict__ for s in store.list()]}, ensure_ascii=False))
        return 0
    if op != "say":
        print(json.dumps({"ok": False, "reason": "op_unknown", "text": f"Unbekannter Aufruf {op}"}))
        return 2
    client = env_client()
    try:
        reply = say(
            store, client, str(req.get("text", "")),
            classify=env_classify,
            role=os.environ.get("ADC_MCP_ROLE", "assistant"),
            max_class=os.environ.get("ADC_MCP_MAX_CLASS", "Internal"),
            task_id=req.get("task_id") or None,
            spoken=bool(req.get("spoken")),
            new_task=bool(req.get("new_task")),
        )
    finally:
        if client:
            client.close()
    print(json.dumps(reply.to_dict(), ensure_ascii=False))
    return 0 if reply.ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
