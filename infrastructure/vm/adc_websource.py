#!/usr/bin/env python3
"""Holt oeffentliche Quellen fuer die Recherche der ADC-Agenten (Host, Iteration 8). Nur Standardbibliothek.

Die VM hat kein Internet; dieses Skript laeuft auf dem Host und schreibt Markdown-Dateien (je Quelle eine Datei, mit Quelle, URL,
Abrufdatum und Lizenzhinweis), die danach per `adc-task research <dateien>` lokal zusammengefasst werden.
Genutzt werden nur offizielle Schnittstellen: arXiv-API und Wikipedia-API. In die Anfragen gehen ausschliesslich Suchbegriffe,
keine Daten aus ADC. Hoeflich: eigener User-Agent ohne Personenbezug, Pause zwischen Anfragen.

Aufruf:
  adc_websource.py arxiv "quantum machine learning" [--n 6] [--out ORDNER]
  adc_websource.py wikipedia "Quantum machine learning" [--lang en|de] [--out ORDNER]
  adc_websource.py news [--n 12] [--out ORDNER]       Schlagzeilen aus oeffentlichen RSS-Feeds (Tagesschau, DW, BBC)
Ausgabe: Pfade der geschriebenen Dateien (eine je Zeile). Standard-Ordner: ~/Projekte/adc-research/quellen/<Zeitstempel>.
"""
import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

UA = "adc-research/1.0 (local research helper)"
MAX_CHARS = 3600  # der Agent liest je Datei 4000 Zeichen
NS = {"a": "http://www.w3.org/2005/Atom"}


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "quelle"


def write(out: Path, name: str, title: str, source: str, url: str, license_note: str, body: str) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"{name}.md"
    head = (f"# {title}\n\nQuelle: {source}\nURL: {url}\nAbruf: {time.strftime('%Y-%m-%d')}\nLizenz/Hinweis: {license_note}\n\n")
    p.write_text(head + body[: MAX_CHARS - len(head)] + "\n")
    return p


def arxiv(query: str, n: int, out: Path) -> list[Path]:
    q = urllib.parse.urlencode({"search_query": f'all:"{query}"', "start": 0, "max_results": n, "sortBy": "relevance"})
    root = ET.fromstring(get(f"https://export.arxiv.org/api/query?{q}"))
    paths = []
    for i, e in enumerate(root.findall("a:entry", NS), 1):
        title = " ".join((e.findtext("a:title", "", NS)).split())
        summary = " ".join((e.findtext("a:summary", "", NS)).split())
        authors = ", ".join(a.findtext("a:name", "", NS) for a in e.findall("a:author", NS))[:200]
        url = e.findtext("a:id", "", NS)
        date = (e.findtext("a:published", "", NS) or "")[:10]
        body = f"Autoren: {authors}\nVeroeffentlicht: {date}\n\nZusammenfassung (Abstract):\n{summary}"
        paths.append(write(out, f"arxiv-{i:02d}-{slug(title)}", title, "arXiv", url,
                           "Abstracts: arXiv-Nutzungsbedingungen, Metadaten frei; Volltext je Autorenlizenz", body))
    return paths


def wikipedia(term: str, lang: str, out: Path) -> list[Path]:
    q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "explaintext": 1, "redirects": 1, "titles": term,
                                "format": "json"})
    pages = json.loads(get(f"https://{lang}.wikipedia.org/w/api.php?{q}"))["query"]["pages"]
    paths = []
    for p in pages.values():
        if "missing" in p:
            continue
        url = f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(p['title'].replace(' ', '_'))}"
        paths.append(write(out, f"wikipedia-{lang}-{slug(p['title'])}", p["title"], f"Wikipedia ({lang})", url,
                           "CC BY-SA 4.0 (Wikipedia-Autoren), Namensnennung beachten", p.get("extract", "")))
    return paths


FEEDS = [  # offizielle RSS-Feeds oeffentlich-rechtlicher Sender; Schlagzeile, Kurztext und Link, keine Volltexte
    ("tagesschau", "Tagesschau (ARD)", "https://www.tagesschau.de/index~rss2.xml"),
    ("dw", "Deutsche Welle (DW)", "https://rss.dw.com/rdf/rss-de-all"),
    ("bbc-world", "BBC News World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
]


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def news(n: int, out: Path) -> list[Path]:
    paths = []
    for key, name, url in FEEDS:
        try:
            root = ET.fromstring(get(url))
        except (OSError, ET.ParseError) as e:
            print(f"Hinweis: {name} nicht lesbar ({e})", file=sys.stderr)
            continue
        lines = []
        for it in [e for e in root.iter() if local(e.tag) == "item"][:n]:
            f = {local(c.tag): " ".join((c.text or "").split()) for c in it}
            desc = re.sub(r"<[^>]+>", "", f.get("description", ""))[:160]
            lines.append(f"- **{f.get('title', '?')}** ({(f.get('pubDate') or f.get('date') or '')[:25]}) {desc} <{f.get('link', '')}>")
        if lines:
            paths.append(write(out, f"news-{key}", f"Schlagzeilen {name}", name, url,
                               "Oeffentlicher RSS-Feed; nur Schlagzeilen und Kurztext, Rechte beim Sender", "\n".join(lines)))
    return paths


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("arxiv")
    a.add_argument("query")
    a.add_argument("--n", type=int, default=6)
    w = sub.add_parser("wikipedia")
    w.add_argument("term")
    w.add_argument("--lang", default="en", choices=["en", "de"])
    nw = sub.add_parser("news")
    nw.add_argument("--n", type=int, default=12)
    for s in (a, w, nw):
        s.add_argument("--out", default="")
    args = ap.parse_args()
    out = Path(args.out) if args.out else Path.home() / "Projekte/adc-research/quellen" / time.strftime("%Y%m%dT%H%M%S")
    if args.cmd == "arxiv":
        paths = arxiv(args.query, min(max(args.n, 1), 10), out)
    elif args.cmd == "news":
        paths = news(min(max(args.n, 1), 20), out)
    else:
        paths = wikipedia(args.term, args.lang, out)
    if not paths:
        print("Keine Treffer.", file=sys.stderr)
        return 1
    for p in paths:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
