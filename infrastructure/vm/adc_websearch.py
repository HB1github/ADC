"""Allgemeine Webrecherche (Host, Iteration 8): Brave Search API -> Seiten abrufen -> Markdown mit Quelle -> lokale Zusammenfassung.
Die VM bleibt ohne Internet. Schutzmassnahmen:
- Der Suchbegriff geht nur hinaus, wenn die ADC-Klassifizierung (Regeln, in der VM, auditiert) kein Secret/Restricted-Muster findet.
- Nur http/https, robots.txt wird beachtet, keine privaten/lokalen Adressen (auch nicht ueber Weiterleitungen), Groessen- und Zeitlimits.
- Seiteninhalt ist Text-Daten (kein JavaScript, keine Formulare); der Agent hat keine Werkzeuge, ausgefuehrt wird nie etwas.
Suche: Brave Search API (Schluessel `~/adc-secrets/brave.key`, wird nie ausgegeben). Kosten: Brave gibt ca. 1.000 Anfragen im Monat Guthaben,
darueber wird abgerechnet. Deshalb zaehlt das Skript mit und sperrt hart bei 25 Anfragen pro Tag und 900 pro Monat (`brave-usage.json`).
Nicht genutzt: DuckDuckGo (Bot-Pruefung, wird nicht umgangen), Googles Ergebnisseite (verboten), Googles Custom-Search-API (fuer Neukunden geschlossen).
Aufruf: adc_websearch.py "Frage" [--n 6] [--out ORDNER]"""
import argparse
import html.parser
import ipaddress
import json
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

UA = "adc-research/1.0 (local research helper)"
KEYFILE = Path.home() / "adc-secrets/brave.key"
API = "https://api.search.brave.com/res/v1/web/search"
SSH = ["ssh", "-i", str(Path.home() / ".ssh/adc_vm_key"), "-p", "2223", "-o", "ConnectTimeout=5", "deb@127.0.0.1"]
GATE = ("~/adc-wp1b/bin/adc-core classify --db ~/adc-wp1b/run/audit.db --audit-key-file ~/adc-wp1b/run/audit.key "
        "--actor websearch --no-model")
MAX_BYTES, PAGE_CHARS, SKIP = 1_500_000, 3200, {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "aside"}


USAGE = Path.home() / "Projekte/adc-research/brave-usage.json"
LIMIT_DAY, LIMIT_MONTH = 25, 900


def usage_ok(path: Path = USAGE, today: str | None = None) -> tuple[bool, str]:
    """Haelt das Kontingent ein (zaehlt eine Anfrage, wenn erlaubt). Kosten entstehen bei Brave erst ueber dem Gratis-Guthaben."""
    today = today or time.strftime("%Y-%m-%d")
    try:
        u = json.loads(path.read_text())
    except (OSError, ValueError):
        u = {}
    month = sum(v for k, v in u.items() if k.startswith(today[:7]))
    if u.get(today, 0) >= LIMIT_DAY:
        return False, f"Tageslimit der Websuche erreicht ({LIMIT_DAY} Anfragen). Morgen wieder."
    if month >= LIMIT_MONTH:
        return False, f"Monatslimit der Websuche erreicht ({LIMIT_MONTH} Anfragen, Schutz vor Kosten bei Brave)."
    u[today] = u.get(today, 0) + 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(u))
    return True, ""


def api_key() -> str | None:
    try:
        return KEYFILE.read_text().strip() or None
    except OSError:
        return None


def query_allowed(query: str) -> tuple[bool, str]:
    """Regel-Pruefung des Suchbegriffs ueber adc-core (auditiert). Nur Treffer von Regeln (rule_*) sperren."""
    r = subprocess.run([*SSH, GATE], input=query, capture_output=True, text=True, check=False, timeout=60)
    try:
        reason = json.loads(r.stdout)["reason"]
    except (ValueError, KeyError):
        return False, "gate_unavailable"
    return not reason.startswith("rule_"), reason


def safe_url(url: str) -> bool:
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except OSError:
        return False
    return all(ipaddress.ip_address(i[4][0]).is_global for i in infos)


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not safe_url(newurl):
            raise urllib.error.URLError("unsichere Weiterleitung")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Text(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in SKIP

    def handle_endtag(self, tag):
        self.skip = max(0, self.skip - (tag in SKIP))

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(" ".join(data.split()))


def extract_text(markup: str) -> str:
    p = Text()
    p.feed(markup)
    return "\n".join(x for x in p.parts if len(x) >= 25)[:PAGE_CHARS]


def robots_ok(url: str) -> bool:
    p = urllib.parse.urlparse(url)
    rp = urllib.robotparser.RobotFileParser(f"{p.scheme}://{p.netloc}/robots.txt")
    try:
        rp.parse(urllib.request.urlopen(urllib.request.Request(rp.url, headers={"User-Agent": UA}), timeout=10).read().decode("utf-8", "ignore").splitlines())
    except (OSError, ValueError):
        return True  # keine robots.txt erreichbar: ueblich erlaubt
    return rp.can_fetch(UA, url)


def fetch_page(url: str) -> str:
    if not safe_url(url) or not robots_ok(url):
        return ""
    opener = urllib.request.build_opener(SafeRedirect)
    try:
        with opener.open(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"}), timeout=15) as r:
            if "html" not in (r.headers.get("Content-Type") or ""):
                return ""
            return extract_text(r.read(MAX_BYTES).decode(r.headers.get_content_charset() or "utf-8", "ignore"))
    except (OSError, ValueError):
        return ""


def search(query: str, key: str, n: int) -> list[dict]:
    q = urllib.parse.urlencode({"q": query, "count": n, "country": "de", "search_lang": "de", "safesearch": "moderate"})
    req = urllib.request.Request(f"{API}?{q}", headers={"X-Subscription-Token": key, "Accept": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    return [{"title": x.get("title", ""), "url": x.get("url", ""), "snippet": re.sub(r"<[^>]+>", "", x.get("description", "")),
             "age": x.get("age", "")} for x in (data.get("web") or {}).get("results", [])][:n]


def run(query: str, n: int, out: Path) -> tuple[list[Path], str]:
    """Liefert (Dateien, Hinweis). Hinweis ist leer bei Erfolg."""
    key = api_key()
    ok, reason = query_allowed(query)
    if not ok:
        return [], f"Der Suchbegriff wurde nicht gesendet (Sicherheitsregel: {reason}). Bitte ohne vertrauliche Angaben formulieren."
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    if not key:
        return [], ("Websuche nicht eingerichtet: Es fehlt der Brave-Search-Schluessel (~/adc-secrets/brave.key). Hinweis: Brave verlangt "
                    "fuer den Schluessel eine Zahlungskarte (ca. 1.000 Anfragen im Monat Guthaben); dieses Programm sperrt bei 900 im Monat.")
    allowed, why = usage_ok()
    if not allowed:
        return [], why
    try:
        results = search(query, key, n)
    except (OSError, ValueError) as e:
        return [], f"Die Suche ist fehlgeschlagen oder wurde begrenzt ({str(e)[:80]}). Bitte spaeter erneut versuchen."
    for i, res in enumerate(results, 1):
        body = fetch_page(res["url"])
        text = (f"# {res['title']}\n\nQuelle: Websuche (Brave Search)\nURL: {res['url']}\nAbruf: {time.strftime('%Y-%m-%d')} "
                f"{res['age']}\nHinweis: Auszug einer oeffentlichen Webseite, Inhalte unueberprueft; Rechte beim Anbieter.\n\n"
                f"Treffertext: {res['snippet']}\n\n{body}\n")
        p = out / f"web-{i:02d}.md"
        p.write_text(text[:3900])
        paths.append(p)
        time.sleep(0.5)
    return paths, "" if paths else "Die Suche lieferte keine Treffer."


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("query")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    out = Path(a.out) if a.out else Path.home() / "Projekte/adc-research/web" / time.strftime("%Y%m%dT%H%M%S")
    paths, note = run(a.query, min(max(a.n, 1), 10), out)
    if note:
        print(note, file=sys.stderr)
        return 1
    for p in paths:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
