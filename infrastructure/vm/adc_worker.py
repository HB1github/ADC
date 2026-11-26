#!/usr/bin/env python3
"""ADC-Worker (Host, Iteration 8): bearbeitet Paperclip-Aufgaben, die einem ADC-Agenten zugewiesen sind.
Die VM hat kein Internet; der Worker holt Quellen auf dem Host, laesst den Agenten lokal arbeiten (adc-task, Broker, Audit) und
schreibt das Ergebnis als Kommentar in die Aufgabe (Status done). Nur Standardbibliothek.

Aufgabentypen (Rolle `research`): Titel mit "Bitcoin/BTC" und "Preis/Kurs/Diagramm" (z. B. "Bitcoin Preis Diagramm 2020-2026") ->
Kurstabelle und Diagramm (adc_marketdata, rechnerisch ohne Modell); Titel mit "Nachrichten/News/Schlagzeilen" -> adc-news;  Titel "Recherche: <Thema>" -> adc-report;
jede Rolle: Aufgabe mit Beschreibung (>= 80 Zeichen) -> der Agent bearbeitet den Text (Zusammenfassung/Pruefung/Entscheidungsvorlage/Status).
Alles andere wird mit einer Erklaerung abgelehnt (cancelled), nichts wird geraten.
Aufruf: adc_worker.py once | loop [Sekunden]      Zustand: ~/Projekte/adc-research/worker-state.json"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = os.environ.get("ADC_VM_KEY", str(Path.home() / ".ssh/adc_vm_key"))
SSH = ["ssh", "-i", KEY, "-p", "2223", "-o", "ConnectTimeout=5", "deb@127.0.0.1"]
STATE = Path.home() / "Projekte/adc-research/worker-state.json"
CORE_VM = HERE / "adc-core-vm.sh"
AUDIT_DB = os.environ.get("ADC_WORKER_AUDIT_DB", "/home/deb/adc-wp1b/run/audit.db")
AUDIT_KEY = os.environ.get("ADC_WORKER_AUDIT_KEY_FILE", "/home/deb/adc-wp1b/run/audit.key")
AUDIT_ON = os.environ.get("ADC_WORKER_AUDIT", "1") != "0"
ROLES = {"research", "qm", "ceo", "project_management"}
MAX_COMMENT = 12000
MAX_ATTEMPTS = 3
HINT = ("Schreibe einfach, was du moechtest, z. B. 'Wettervorhersage fuer morgen in Muenchen', 'Wichtigste Nachrichten heute', "
        "'Recherchiere zu Quantencomputing' oder 'Bitcoin Kursverlauf seit 2021' (Rolle research).")
HELP = """**Das kann ich (lokal, ohne Cloud):**

- **Nachrichten:** "Was sind die wichtigsten Nachrichten heute?" (Tagesschau, DW, BBC, nur Schlagzeilen)
- **Recherche:** "Recherchiere zu Quantencomputing und KI" (arXiv-Abstracts und Wikipedia, kein Volltext)
- **Kurse:** Bitcoin, Gold, Silber (12 Monate, Naeherung), Ethereum, Solana, BNB, XRP, Cardano, Dogecoin, Litecoin, Chainlink, Avalanche, Polkadot, TRON, z. B. "Ethereum Kursverlauf seit 2021" (Tabelle und Diagramm, rechnerisch). Bei "Vorhersage bis Ende 2026" gibt es keine Prognose, sondern eine **Szenario-Bandbreite** aus der bisherigen Schwankung. Folgefrage fuer Bitcoin: "Vergleiche und verifiziere mit anderen Quellen"
- **Wetter:** "Wettervorhersage fuer morgen in Hamburg" (Open-Meteo, bis 7 Tage)
- **Folgefragen zu Anhaengen/Projekten:** weiterer Kommentar mit einer neuen Frage (z. B. "Erstelle daraus einen Umsetzungsplan"), der Agent liest dasselbe Material erneut
- **Anhaenge und Projektpfade:** Datei anhaengen (Bild, PDF, Text) und/oder einen Pfad wie `/home/hb/Projekte/<Projekt>` nennen, dazu die Frage: der Agent liest das Material lokal und beantwortet die Frage
- **Eigene Links:** Titel/Beschreibung mit einer Frage und Links (z. B. aus deiner Browsersuche): ich lese genau diese Seiten und beantworte die Frage daraus, ohne Limit und ohne Schluessel
- **Allgemeine Fragen:** Fuege passende Quellenlinks in die Beschreibung ein.
- **Text bearbeiten:** Text in die Beschreibung (ab 80 Zeichen), Rolle waehlen: research (zusammenfassen), qm (pruefen), ceo (Entscheidungsvorlage), project_management (Projektstatus)

Formuliere frei in deinen Worten; Nachrichten, Recherche, Kurs und Wetter gehoeren zur Rolle **research**. Ergebnisse sind Entwuerfe."""
ASK_PLACE = "Fuer welchen Ort soll ich das Wetter abrufen? Antworte einfach mit einem Kommentar, z. B. `Muenchen`."


def extract_urls(text: str) -> list[str]:
    """Links aus dem Text (http/https), ohne Satzzeichen am Ende, ohne Doppelte."""
    out = []
    for u in re.findall(r"https?://[^\s<>\"')\]]+", text):
        u = u.rstrip(".,;:!?")
        if u not in out:
            out.append(u)
    return out


def route(role: str, title: str, description: str, comments: list[str]) -> tuple[str, str]:
    """Waehlt den Aufgabentyp: ('links'|'chart'|'news'|'report'|'text'|'unsupported', Argument)."""
    t = re.sub(r"[,;]?\s*assignee\b.*$", "", title.strip(), flags=re.IGNORECASE)  # versehentlich in den Titel getippte Zuweisung
    urls = extract_urls("\n".join([title, description, *comments[-1:]]))
    if urls and role == "research":  # Nutzer nennt Seiten: nur diese lesen und die Frage daraus beantworten
        return "links", json.dumps({"urls": urls[:6], "question": re.sub(r"https?://\S+", "", f"{t}\n{description}").strip()[:600]})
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
    cs = task["comments"]
    if len(cs) >= 2 and "Fuer welchen Ort" in cs[-2]:  # Antwort auf die Rueckfrage nach dem Ort
        from adc_weather import weather
        day = next((d for d in ("uebermorgen", "morgen", "heute", "woche") if d in task["title"].lower().replace("ü", "ue")), "morgen")
        place = re.sub(r"[^\w .,'-]", "", cs[-1]).strip()[:60]
        return True, weather(place, day)
    kind, arg = followup_kind(task["title"], cs)
    if kind == "unsupported":
        from adc_material import extract_paths
        paths = extract_paths("\n".join([task["title"], task["description"]]))
        if task.get("attachments") or paths:  # Folgefrage zu Anhaengen/Projektpfaden der Aufgabe
            ok, text, _ = material_answer(task, paths, question=cs[-1])
            return ok, text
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


def run_script(name: str, *args: str, env: dict | None = None) -> tuple[int, str, str]:
    p = subprocess.run([str(HERE / name), *args], capture_output=True, text=True, check=False, timeout=1800,
                       env={**os.environ, **(env or {})})
    return p.returncode, p.stdout, p.stderr


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def audit(event: str, actor: str, payload: dict) -> bool:
    """Signierter Audit-Eintrag in der VM (nur Hashes). False = Audit nicht erreichbar/nicht geschrieben."""
    if not AUDIT_ON:
        return True
    try:
        p = subprocess.run(["bash", str(CORE_VM), "audit-append", "--db", AUDIT_DB, "--audit-key-file", AUDIT_KEY,
                            "--event-type", event, "--actor", actor, "--payload", json.dumps(payload, sort_keys=True)],
                           capture_output=True, text=True, timeout=90, check=False)
        return p.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


@contextmanager
def intent_audit_env(run_id: str):
    """Der Intent-Router laeuft im Worker-Prozess: Audit-Umgebung nur fuer diesen Modellaufruf setzen."""
    keys = {"ADC_AUDIT_DB": AUDIT_DB, "ADC_AUDIT_KEY_FILE": AUDIT_KEY, "ADC_CORE_BIN": str(CORE_VM),
            "ADC_AGENT": "worker:intent", "PAPERCLIP_RUN_ID": run_id}
    old = {k: os.environ.get(k) for k in keys}
    os.environ.update(keys)
    try:
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def links_answer(task: dict, arg: str) -> tuple[bool, str, str]:
    """Der Nutzer nennt Links (z. B. aus seiner eigenen Browsersuche): Seiten abrufen (robots.txt, SSRF-Schutz) und lokal beantworten."""
    from adc_websearch import fetch_page
    data = json.loads(arg)
    out = Path.home() / "Projekte/adc-research/links" / time.strftime("%Y%m%dT%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    paths, failed = [], []
    for i, url in enumerate(data["urls"], 1):
        body = fetch_page(url)
        if len(body) < 80:
            failed.append(url)
            continue
        p = out / f"seite-{i:02d}.md"
        p.write_text(f"# {url}\n\nQuelle: vom Nutzer genannte Seite\nURL: {url}\nAbruf: {time.strftime('%Y-%m-%d')}\n"
                     f"Hinweis: Auszug einer oeffentlichen Webseite, Inhalte unueberprueft; Rechte beim Anbieter.\n\n{body}\n"[:3900])
        paths.append(p)
    if not paths:
        return False, ("Keine der Seiten liess sich lesen (robots.txt, Bezahlschranke, JavaScript-Seite oder nicht erreichbar): "
                       + ", ".join(failed)), "cancelled"
    frage = out / "00-frage.md"
    frage.write_text(f"# Frage\n\n{data['question'] or task['title']}\n")
    rc, text, err = run_script("adc-task.sh", "research", str(frage), *map(str, paths), env={"ADC_NO_BRAIN": "1"})
    if rc != 0 or not text.strip():
        return False, f"Zusammenfassung fehlgeschlagen oder blockiert (Audit pruefen). {(text + err).strip()[-200:]}", "cancelled"
    note = ("\n\nNicht lesbar (uebersprungen): " + ", ".join(failed)) if failed else ""
    return True, text.strip() + "\n\n**Quellen (von dir genannt, unueberprueft):**\n" + "\n".join(f"- <{u}>" for u in data["urls"]) + note, "done"


def material_answer(task: dict, paths: list[Path], question: str = "") -> tuple[bool, str, str]:
    """Anhaenge (Bild/PDF/Text) und lokale Projektpfade lesbar machen und die Frage lokal beantworten."""
    from adc_material import attachment_text, chunks, project_overview, read_text
    out = Path.home() / "Projekte/adc-research/material" / time.strftime("%Y%m%dT%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    parts: list[tuple[str, str]] = []
    sources: list[str] = []
    for a in task.get("attachments", [])[:3]:
        remote = f"/tmp/adc-att-{a['id']}"
        vm("python3", "adc-wp1b/infrastructure/vm/adc_tasks.py", "fetch", a["id"], remote)
        local = out / re.sub(r"[^\w.-]", "_", a["name"])[:60]
        subprocess.run(["scp", "-q", "-i", KEY, "-P", "2223", f"deb@127.0.0.1:{remote}", str(local)], check=False, timeout=120)
        vm("rm", "-f", remote)
        text = attachment_text(local, a["type"], a["name"]) if local.exists() else ""
        if not text.strip():
            sources.append(f"Anhang {a['name']} (nicht lesbar: Typ {a['type'] or 'unbekannt'})")
            continue
        sources.append(f"Anhang {a['name']}")
        slug = re.sub(r"\W+", "-", Path(a["name"]).stem.lower())[:30]
        parts += [(f"anhang-{slug}-teil{i}.md", f"# Anhang {a['name']} (Teil {i})\n\n{c}") for i, c in enumerate(chunks(text)[:4], 1)]
    for p in paths[:2]:
        sources.append(f"Pfad {p}")
        if p.is_dir():
            parts += [(f"{n}.md" if not n.endswith(".md") else n, t) for n, t in project_overview(p)]
        else:
            parts += [(f"projekt-{p.stem}-teil{i}.md", f"# {p.name} (Teil {i})\n\n{c}") for i, c in enumerate(chunks(read_text(p))[:3], 1)]
    if not parts:
        return False, "Weder die Anhaenge noch die genannten Pfade liessen sich lesen (nur Bilder, PDF, Text; Pfade nur unter Projekte, Dokumente, Downloads).", "cancelled"
    frage = out / "00-frage.md"
    roles = []
    if any(n.startswith("anhang-") for n, _ in parts):
        roles.append("- Dateien `anhang-*`: das angehaengte Dokument, auf das sich die Frage bezieht (\"es\", \"das\", \"dieser Vorschlag\").")
    if any(n.startswith("projekt-") for n, _ in parts):
        roles.append("- Dateien `projekt-*`: das Projekt des Nutzers (\"unser Projekt\"), das mit dem Anhang verglichen werden soll.")
    if question:  # Folgefrage zu demselben Material
        task_note = ("Beantworte die Folgefrage des Nutzers anhand von Anhang und Projekt. Stuetze dich nur auf das Material; was nicht darin steht, "
                     "nenne als offen. Erfinde keine Dateien, Tabellen oder Funktionen.")
    else:
        task_note = ("Vorgehen: Lies zuerst den Anhang und fasse in einem Satz zusammen, was er verlangt. Pruefe dann am Projekt, was davon "
                     "schon vorhanden ist (mit Beleg aus den Projektdateien), was fehlt und welche Risiken es gibt. Antworte zuerst kurz mit "
                     "ja / teilweise / nein. Nenne ausdruecklich auch, was in den Projektdateien NICHT zu finden ist (Fehlendes); "
                     "als vorhanden zaehlt nur, was woertlich in den Projektdateien steht. Erfinde keine Dateien, Tabellen oder Funktionen."
                     ) if len(roles) == 2 else ""
    head = f"{question}\n\n(Ausgangsfrage: {task['title']})" if question else f"{task['title']}\n\n{task['description']}"
    frage.write_text(f"# Frage\n\n{head}\n\n## Einordnung des Materials\n\n" + "\n".join(roles)
                     + f"\n\n{task_note}\n\nMaterial: {'; '.join(sources)}\n")
    files = [frage]
    for name, text in parts[:9]:
        f = out / name
        f.write_text(text[:3900])
        files.append(f)
    rc, text, err = run_script("adc-task.sh", task["role"], *map(str, files), env={"ADC_NO_BRAIN": "1", "ADC_MODEL": "gemma4:12b"})
    if rc != 0 or not text.strip():
        return False, f"Zusammenfassung fehlgeschlagen oder blockiert (Audit pruefen). {(text + err).strip()[-200:]}", "cancelled"
    skipped = f"\n\nNur die ersten {min(len(parts), 9)} von {len(parts)} Abschnitten wurden gelesen." if len(parts) > 9 else ""
    return True, text.strip() + "\n\n**Material (lokal gelesen):** " + "; ".join(sources) + skipped, "done"


def dispatch_intent(task: dict, it: dict) -> tuple[bool, str, str] | None:
    """Fuehrt einen erkannten Aufgabentyp aus (ohne feste Syntax). None = nicht zustaendig."""
    role, kind = task["role"], it["intent"]
    if kind in ("help", "unsupported"):
        return kind == "help", HELP, "done" if kind == "help" else "cancelled"
    if role != "research":
        return False, f"Diese Art Aufgabe gehoert zur Rolle **research**; bitte dort zuweisen (aktuell: {role}).\n\n" + HELP, "cancelled"
    if kind == "weather":
        if not it.get("location"):
            return True, ASK_PLACE, "in_progress"
        from adc_weather import weather
        return True, weather(it["location"], it.get("day") or ""), "done"
    if kind == "chart":
        from adc_marketdata import report
        asset = (it.get("asset") or "btc").lower()
        y1, y2, fc = it.get("year_from") or 2020, it.get("year_to") or time.localtime().tm_year, bool(it.get("forecast"))
        res = report(asset, y1, y2, fc)
        if res:
            return True, res[0], "done"
        return False, "Fuer diesen Markt ist keine Kursquelle vorhanden. Fuege passende Quellenlinks in die Beschreibung ein.", "cancelled"
    if kind == "news":
        rc, out, err = run_script("adc-news.sh", "10")
    else:  # report
        topic = it.get("topic_en") or task["title"]
        rc, out, err = run_script("adc-report.sh", topic, topic)
        m = re.search(r"^Bericht: (.+)$", out, re.MULTILINE)
        if rc == 0 and m and Path(m.group(1)).is_file():
            out = Path(m.group(1)).read_text()
    if rc != 0 or not out.strip():
        return False, f"Der Lauf ist fehlgeschlagen oder wurde blockiert. Details im Audit. {(out + err).strip()[-200:]}", "cancelled"
    return True, out.strip(), "done"


def handle(task: dict) -> tuple[bool, str, str]:
    from adc_material import extract_paths
    paths = extract_paths("\n".join([task["title"], task["description"], *task["comments"][-1:]]))
    if task.get("attachments") or paths:  # Material vorhanden: lesen und beantworten
        return material_answer(task, paths)
    kind, arg = route(task["role"], task["title"], task["description"], task["comments"])
    role = task["role"]
    if kind == "unsupported":
        from adc_intent import (
            classify,  # freie Sprache: lokales Modell waehlt nur aus erlaubten Aufgabentypen
        )
        with intent_audit_env(task["identifier"]):  # Modellaufruf des Intent-Routers signiert protokollieren
            it = classify(task["title"], task["description"])
        print(f"  Absicht erkannt: {it}", flush=True)
        return dispatch_intent(task, it) or (False, HELP, "cancelled")
    if kind == "links":
        return links_answer(task, arg)
    if kind == "chart":
        from adc_marketdata import (
            btc,  # lokal: Marktdaten rechnerisch, ohne Agentenlauf
        )
        y1, y2 = (int(x) for x in arg.split())
        return True, btc(y1, y2)[0], "done"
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
                       f"Tipp: Ein englisches Stichwort als Thema (`Recherche: quantum machine learning`). Ausgabe: {(out + err).strip()[-200:]}"), "cancelled"
    return True, out.strip(), "done"


class PostError(RuntimeError):
    """Das Ergebnis ist nicht in der Aufgabe angekommen."""


def post(task: dict, ok: bool, text: str, status: str = "") -> None:
    head = f"**{task['role']} (ADC-Worker, lokal, Entwurf: bitte pruefen)**\n\n" if ok else f"**{task['role']} (ADC-Worker)**\n\n"
    body = head + (text[:MAX_COMMENT] + ("\n\n[gekuerzt]" if len(text) > MAX_COMMENT else ""))
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(body)
    remote = f"/tmp/adc-comment-{task['identifier']}.md"
    subprocess.run(["scp", "-q", "-i", KEY, "-P", "2223", f.name, f"deb@127.0.0.1:{remote}"], check=True, timeout=60)
    Path(f.name).unlink()
    r = vm("python3", "adc-wp1b/infrastructure/vm/adc_tasks.py", "comment", task["id"], remote)
    if r.returncode != 0:
        raise PostError(f"Kommentar nicht gespeichert: {r.stderr.strip()[-200:]}")
    r = vm("python3", "adc-wp1b/infrastructure/vm/adc_tasks.py", "status", task["id"], status or ("done" if ok else "cancelled"))
    if r.returncode != 0:  # Kommentar steht schon: nicht wiederholen, sonst doppelt
        print(f"  Status der Aufgabe {task['identifier']} nicht gesetzt: {r.stderr.strip()[-200:]}", file=sys.stderr, flush=True)
    vm("rm", "-f", remote)


def once() -> int:
    r = vm("python3", "adc-wp1b/infrastructure/vm/adc_tasks.py", "list")
    if r.returncode != 0:
        msg = r.stderr.strip()[-200:]
        if msg != getattr(once, "last_error", None):  # nur bei Aenderung melden, sonst waechst das Log bei ausgeschalteter VM
            print(f"{time.strftime('%H:%M:%S')} VM/Paperclip nicht erreichbar: {msg}", file=sys.stderr, flush=True)
            once.last_error = msg
        return 1
    if getattr(once, "last_error", None):
        print(f"{time.strftime('%H:%M:%S')} VM/Paperclip wieder erreichbar", flush=True)
        once.last_error = None
    state, n = load_state(), 0
    for task in json.loads(r.stdout):
        if task["role"] not in ROLES:
            continue
        follow = task["id"] in state
        if follow and (not task["comments"] or is_worker_comment(task["role"], task["comments"][-1])):
            continue  # schon bearbeitet, kein neuer Kommentar des Nutzers
        print(f"{time.strftime('%H:%M:%S')} {task['identifier']} ({task['role']}){' Folgefrage' if follow else ''}: {task['title'][:60]}",
              flush=True)
        attempts = state.setdefault("attempts", {})
        key = f"{task['id']}:{sha(task['comments'][-1] if task['comments'] else '')[:12]}"  # neuer Kommentar = neuer Anlauf
        if attempts.get(key, 0) >= MAX_ATTEMPTS:
            continue
        actor = f"worker:{task['role']}"
        if not audit("worker_run_start", actor, {"run_id": task["identifier"], "followup": follow,
                                                 "title_sha256": sha(task["title"]),
                                                 "description_sha256": sha(task["description"] or "")}):
            print("  -> Audit nicht erreichbar: Aufgabe bleibt offen (fail-closed)", flush=True)
            return 1
        attempts[key] = attempts.get(key, 0) + 1  # vor dem Lauf gezaehlt: auch Abstuerze sind begrenzt
        save_state(state)
        try:
            if follow:
                (ok, text), status = handle_followup(task), "done"
            else:
                ok, text, status = handle(task)
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            ok, text, status = False, f"Interner Fehler im Worker: {e}", ""
        try:
            post(task, ok, text, status)
        except (PostError, OSError, subprocess.SubprocessError) as e:
            audit("worker_run_end", actor, {"run_id": task["identifier"], "ok": False, "status": "post_failed",
                                            "out_sha256": sha(text)})
            gave_up = " Gebe auf; ein neuer Kommentar startet einen neuen Anlauf." if attempts[key] >= MAX_ATTEMPTS else ""
            print(f"  -> nicht zugestellt (Versuch {attempts[key]}/{MAX_ATTEMPTS}): {e}{gave_up}", file=sys.stderr, flush=True)
            continue
        state[task["id"]] = time.strftime("%FT%T")
        attempts.pop(key)
        save_state(state)
        audit("worker_run_end", actor, {"run_id": task["identifier"], "ok": ok,
                                        "status": status or ("done" if ok else "cancelled"),
                                        "out_sha256": sha(text)})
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
            try:
                once()
            except (OSError, subprocess.SubprocessError, ValueError, KeyError) as e:  # nie die Schleife verlassen (Dienst bleibt oben)
                print(f"{time.strftime('%H:%M:%S')} Fehler in der Schleife: {e}", file=sys.stderr, flush=True)
            time.sleep(step)
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
