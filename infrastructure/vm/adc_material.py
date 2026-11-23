"""Material fuer den Agenten lesbar machen (Host, Iteration 8): Anhaenge von Paperclip-Aufgaben (Bild, PDF, Text) und lokale
Projektpfade. Alles wird zu kurzen Markdown-Dateien (<= 3.600 Zeichen); die Klassifizierung und das Audit laufen danach im Agentenlauf.
Sicherheit: nur freigegebene Wurzelordner (~/Projekte, ~/Dokumente, ~/Downloads), nie Schluessel/Geheimnisse/Datenbanken/.git/.venv,
nur Textdateien bis 2 MB, nur lesend. Bilder liest ein lokales Vision-Modell (Ollama, T0). Nur Standardbibliothek."""
import base64
import json
import re
import subprocess
import urllib.request
from pathlib import Path

HOME = Path.home()
ROOTS = [HOME / "Projekte", HOME / "Dokumente", HOME / "Downloads"]
DENY_PARTS = {".git", ".venv", "venv", "node_modules", "__pycache__", "target", ".ssh", ".gnupg", "adc-secrets", ".obsidian", ".pytest_cache"}
DENY_SUFFIX = {".db", ".sqlite", ".sqlite3", ".key", ".pem", ".pw", ".env", ".p12", ".pfx", ".token", ".seed"}
TEXT_SUFFIX = {".md", ".txt", ".py", ".rs", ".js", ".mjs", ".ts", ".json", ".toml", ".yaml", ".yml", ".csv", ".html", ".css", ".sh", ".ini",
               ".cfg", ".sql", ".rst"}
CHUNK = 3600
VISION_MODEL = "gemma4:e4b"
OLLAMA = "http://127.0.0.1:11434/api/generate"


def allowed(p: Path) -> bool:
    try:
        r = p.resolve()
    except OSError:
        return False
    return (any(r == root or root in r.parents for root in ROOTS) and not (set(r.parts) & DENY_PARTS)
            and r.suffix.lower() not in DENY_SUFFIX and not r.name.startswith(".env") and "secret" not in r.name.lower())


def extract_paths(text: str) -> list[Path]:
    """Absolute Pfade im Text (nur freigegebene Wurzelordner, existierend)."""
    out = []
    for m in re.findall(r"(?<![\w/])(/home/[\w.-]+/[^\s,;:\"'<>()\[\]]+)", text):
        p = Path(m.rstrip(".,;:!?"))
        if p.exists() and allowed(p) and p not in out:
            out.append(p)
    return out


def chunks(text: str, size: int = CHUNK) -> list[str]:
    out, cur = [], ""
    for para in re.split(r"\n\s*\n", text.strip()):
        while len(para) > size:
            if cur:
                out.append(cur)
                cur = ""
            out.append(para[:size])
            para = para[size:]
        if len(cur) + len(para) + 2 > size and cur:
            out.append(cur)
            cur = para
        else:
            cur = f"{cur}\n\n{para}" if cur else para
    return out + ([cur] if cur else [])


def read_text(p: Path, limit: int = 20000) -> str:
    if not p.is_file() or not allowed(p) or p.suffix.lower() not in TEXT_SUFFIX or p.stat().st_size > 2_000_000:
        return ""
    return p.read_text(errors="ignore")[:limit]


def project_overview(d: Path) -> list[tuple[str, str]]:
    """Ordner: Uebersicht (Namen, Groessen) und die wichtigsten Dokumente (README, AGENTS, Projektstand, TODO ...)."""
    lines = []
    for p in sorted(d.iterdir()):
        if p.name.startswith(".") or not allowed(p):
            continue
        if p.is_dir():
            kids = sorted(c.name for c in p.iterdir() if not c.name.startswith(".") and allowed(c))[:12]
            lines.append(f"- {p.name}/ ({', '.join(kids)}{', ...' if len(kids) == 12 else ''})")
        else:
            lines.append(f"- {p.name} ({p.stat().st_size} Bytes)")
    files = [(f"projekt-{d.name}-uebersicht.md", f"# Projektordner {d.name}\n\n" + "\n".join(lines))]
    for name in ("README.md", "AGENTS.md", "CLAUDE.md", "Projektstand.md", "ARCHITECTURE.md", "TODO.md"):
        t = read_text(d / name, 2 * CHUNK)
        for i, part in enumerate(chunks(t)[: 2 if name == "README.md" else 1], 1):
            files.append((f"projekt-{d.name}-{name}" + (f"-teil{i}" if name == "README.md" else ""), f"# {name} aus {d.name}\n\n{part}"))
        if len(files) >= 5:
            break
    return files


def transcribe_image(path: Path) -> str:
    """Bildtext lokal auslesen (Vision-Modell, kein Cloud-Dienst)."""
    body = json.dumps({"model": VISION_MODEL, "images": [base64.b64encode(path.read_bytes()).decode()], "stream": False, "think": False,
                       "prompt": "Transkribiere den sichtbaren Text dieses Bildes vollstaendig und wortgetreu in der Originalsprache. "
                                 "Nur den Text, in der Lesereihenfolge, keine Kommentare.",
                       "options": {"temperature": 0, "num_predict": 4000, "num_ctx": 12288}}).encode()
    req = urllib.request.Request(OLLAMA, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["response"].strip()


def attachment_text(path: Path, ctype: str, name: str) -> str:
    suffix = Path(name).suffix.lower()
    if ctype.startswith("image/"):
        return transcribe_image(path)
    if ctype == "application/pdf" or suffix == ".pdf":
        r = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=False, timeout=120)
        return r.stdout[:40000]
    if ctype.startswith("text/") or suffix in TEXT_SUFFIX:
        return path.read_text(errors="ignore")[:40000]
    return ""
