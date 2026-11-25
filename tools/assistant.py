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
    aborted = loaded.state == "aborted"
    return Reply(ok=not aborted, task_id=loaded.task_id, state=loaded.state, cls=loaded.cls,
                 class_reason=class_reason, needs=needs, hits=hits,
                 step=report.get("step"), text=reply_text, sources=src or None,
                 reason=loaded.abort_reason if aborted else report.get("reason"))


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
