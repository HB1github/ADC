#!/usr/bin/env python3
"""ADC-Worker (Host, Iteration 8): bearbeitet Paperclip-Aufgaben, die einem ADC-Agenten zugewiesen sind.
Die VM hat kein Internet; der Worker holt Quellen auf dem Host, laesst den Agenten lokal arbeiten (adc-task, Broker, Audit) und
schreibt das Ergebnis als Kommentar in die Aufgabe (Status done). Nur Standardbibliothek.

Aufgabentypen (Rolle `research`): Titel mit "Bitcoin/BTC" und "Preis/Kurs/Diagramm" (z. B. "Bitcoin Preis Diagramm 2020-2026") ->
Kurstabelle und Diagramm (adc_marketdata, rechnerisch ohne Modell); Titel mit "Nachrichten/News/Schlagzeilen" -> adc-news;  Titel "Recherche: <Thema>" -> adc-report;
jede Rolle: Aufgabe mit Beschreibung (>= 80 Zeichen) -> der Agent bearbeitet den Text (Zusammenfassung/Pruefung/Entscheidungsvorlage/Status).
Alles andere wird mit einer Erklaerung abgelehnt (cancelled), nichts wird geraten.
Aufruf: adc_worker.py once | loop [Sekunden]      Zustand: ~/Projekte/adc-research/worker-state.json"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = os.environ.get("ADC_VM_KEY", str(Path.home() / ".ssh/adc_vm_key"))
SSH = ["ssh", "-i", KEY, "-p", "2223", "-o", "ConnectTimeout=5", "deb@127.0.0.1"]
STATE = Path.home() / "Projekte/adc-research/worker-state.json"
ROLES = {"research", "qm", "ceo", "project_management"}
MAX_COMMENT = 12000
HINT = ("Unterstuetzte Aufgaben: **Nachrichten** (Titel mit 'Nachrichten'), **Recherche: <Thema>** (Rolle research) oder eine Aufgabe "
        "mit ausfuehrlicher Beschreibung (ab 80 Zeichen), die der Agent bearbeitet.")


def route(role: str, title: str, description: str, comments: list[str]) -> tuple[str, str]:
    """Waehlt den Aufgabentyp: ('chart'|'news'|'report'|'text'|'unsupported', Argument)."""
    t = re.sub(r"[,;]?\s*assignee\b.*$", "", title.strip(), flags=re.IGNORECASE)  # versehentlich in den Titel getippte Zuweisung
    if role == "research":
        if re.search(r"\b(btc|bitcoin)\b", t, re.IGNORECASE) and re.search(r"preis|kurs|diagramm|chart|price|verlauf", t, re.IGNORECASE):
            m = re.search(r"(20\d\d)\s*(?:-|–|bis)\s*(20\d\d)", t)
            return "chart", f"{m.group(1)} {m.group(2)}" if m else f"2020 {time.localtime().tm_year}"
        if re.search(r"nachricht|news|schlagzeile", t, re.IGNORECASE):
            return "news", ""
        m = re.match(r"(?:recherche|recherchiere|bericht|report)\s*[:\-]\s*(.{3,80})", t, re.IGNORECASE)
        if m:
            return "report", m.group(1).strip()
    body = "\n\n".join([description.strip(), *[c.strip() for c in comments[-1:]]]).strip()
    if len(description.strip()) >= 80 or len(body) >= 120:
        return "text", f"# {t}\n\n{body}\n"
    return "unsupported", ""


def followup_kind(title: str, comments: list[str]) -> tuple[str, str]:
    """Folgekommentar auf eine erledigte Aufgabe: ('verify', 'von bis') fuer Gegenpruefung von Kursdaten, sonst ('unsupported', '')."""
    last = comments[-1] if comments else ""
    if re.search(r"verifizier|vergleich|gegenpruef|andere[nr]? quellen|coinmarket|coingecko|binance", last, re.IGNORECASE) \
            and any("BTC/USD" in c for c in comments) or re.search(r"\b(btc|bitcoin)\b", title, re.IGNORECASE) \
            and re.search(r"verifizier|gegenpruef|coinmarket|coingecko|binance", last, re.IGNORECASE):
        m = re.search(r"(20\d\d)\s*(?:-|–|bis)\s*(20\d\d)", title)
        return "verify", f"{m.group(1)} {m.group(2)}" if m else f"2020 {time.localtime().tm_year}"
    return "unsupported", ""


def is_worker_comment(role: str, body: str) -> bool:
    return body.startswith(f"**{role} (ADC-Worker")


def handle_followup(task: dict) -> tuple[bool, str]:
    kind, arg = followup_kind(task["title"], task["comments"])
    if kind == "verify":
        from adc_marketdata import verify  # lokal, ohne Agentenlauf
        y1, y2 = (int(x) for x in arg.split())
        return True, verify(y1, y2)
    return False, ("Folgefragen verstehe ich nur als **Gegenpruefung von Kursdaten** (z. B. 'Vergleiche und verifiziere mit anderen Quellen'). "
                   "Fuer etwas Neues bitte eine neue Aufgabe anlegen. " + HINT)


def vm(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([*SSH, *args], capture_output=True, text=True, check=False, timeout=120)


def load_state() -> dict:
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def save_state(s: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s))


def run_script(name: str, *args: str) -> tuple[int, str, str]:
    p = subprocess.run([str(HERE / name), *args], capture_output=True, text=True, check=False, timeout=1800)
    return p.returncode, p.stdout, p.stderr


def handle(task: dict) -> tuple[bool, str]:
    kind, arg = route(task["role"], task["title"], task["description"], task["comments"])
    role = task["role"]
    if kind == "unsupported":
        return False, f"Diese Aufgabe kann ich lokal nicht bearbeiten (Rolle {role}). {HINT}"
    if kind == "chart":
        from adc_marketdata import (
            btc,  # lokal: Marktdaten rechnerisch, ohne Agentenlauf
        )
        y1, y2 = (int(x) for x in arg.split())
        return True, btc(y1, y2)[0]
    if kind == "news":
        rc, out, err = run_script("adc-news.sh", "10")
    elif kind == "report":
        rc, out, err = run_script("adc-report.sh", arg, arg)
        m = re.search(r"^Bericht: (.+)$", out, re.MULTILINE)
        if rc == 0 and m and Path(m.group(1)).is_file():
            out = Path(m.group(1)).read_text()
    else:
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "aufgabe.md"
            f.write_text(arg)
            rc, out, err = run_script("adc-task.sh", role, str(f))
    if rc != 0 or not out.strip():
        why = "Keine Quellen zum Thema gefunden (arXiv/Wikipedia). " if "Keine Quellen" in out + err else ""
        return False, (f"{why}Der Lauf ist fehlgeschlagen oder wurde blockiert (z. B. Secret-Erkennung). Details im Audit. "
                       f"Tipp: Ein englisches Stichwort als Thema (`Recherche: quantum machine learning`). Ausgabe: {(out + err).strip()[-200:]}")
    return True, out.strip()


def post(task: dict, ok: bool, text: str, status: str = "") -> None:
    head = f"**{task['role']} (ADC-Worker, lokal, Entwurf: bitte pruefen)**\n\n" if ok else f"**{task['role']} (ADC-Worker)**\n\n"
    body = head + (text[:MAX_COMMENT] + ("\n\n[gekuerzt]" if len(text) > MAX_COMMENT else ""))
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(body)
    remote = f"/tmp/adc-comment-{task['identifier']}.md"
    subprocess.run(["scp", "-q", "-i", KEY, "-P", "2223", f.name, f"deb@127.0.0.1:{remote}"], check=True, timeout=60)
    Path(f.name).unlink()
    vm("python3", "adc-wp1b/infrastructure/vm/adc_tasks.py", "comment", task["id"], remote)
    vm("python3", "adc-wp1b/infrastructure/vm/adc_tasks.py", "status", task["id"], status or ("done" if ok else "cancelled"))
    vm("rm", "-f", remote)


def once() -> int:
    r = vm("python3", "adc-wp1b/infrastructure/vm/adc_tasks.py", "list")
    if r.returncode != 0:
        print("VM/Paperclip nicht erreichbar:", r.stderr.strip()[-200:], file=sys.stderr)
        return 1
    state, n = load_state(), 0
    for task in json.loads(r.stdout):
        if task["role"] not in ROLES:
            continue
        follow = task["id"] in state
        if follow and (not task["comments"] or is_worker_comment(task["role"], task["comments"][-1])):
            continue  # schon bearbeitet, kein neuer Kommentar des Nutzers
        print(f"{time.strftime('%H:%M:%S')} {task['identifier']} ({task['role']}){' Folgefrage' if follow else ''}: {task['title'][:60]}",
              flush=True)
        state[task["id"]] = time.strftime("%FT%T")
        save_state(state)
        try:
            ok, text = handle_followup(task) if follow else handle(task)
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            ok, text = False, f"Interner Fehler im Worker: {e}"
        post(task, ok, text, "done" if follow else "")
        print(f"  -> {'done' if ok else 'abgelehnt/fehlgeschlagen'}", flush=True)
        n += 1
    return 0


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "once"
    if mode == "once":
        return once()
    if mode == "loop":
        step = int(sys.argv[2]) if len(sys.argv) > 2 else 30
        while True:
            once()
            time.sleep(step)
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
