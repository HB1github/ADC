#!/usr/bin/env python3
"""Prueft, ob coarse-to-fine (die Idee hinter NCM) bei unserer Klassifikation hilft.

Kein Produktionspfad, keine neue Abhaengigkeit: dieselben Prompts wie der Klassifizierer
(aus `classify.rs` gelesen, damit nichts auseinanderlaeuft), dasselbe lokale Modell.
Verglichen werden zwei Reihenfolgen:

    single     Klassenprompt direkt (so arbeitet die Modellstimme heute)
    coarse     zuerst eine grobe Frage (Geschaeftszahlen/Personenbezug?), dann der
               Klassenprompt mit dieser Grobantwort als Hinweis

Gemessen an den 112 strittigen Faellen aus `h14-streit.md` - bewusst Entwicklungsmaterial,
ausdruecklich **nicht** im Holdout. Es wird nichts versiegelt, nichts gemessen, was als
Holdout gelten koennte.

Aufruf:
    tools/ncm_probe.py --file h14-streit.md --limit 20
    tools/ncm_probe.py --file h14-streit.md --mode coarse --json
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLASSIFY_RS = ROOT / "services/adc-core/src/router/classify.rs"
CLASSES = ("Public", "Internal", "Confidential", "Restricted", "Secret")
MAX_TOKENS = 64  # wie classify.rs


def rust_const(name: str, source: str) -> str:
    """Wert einer `const NAME: &str = "..."`-Konstante, inklusive `\\n\\`-Zeilenfortsetzung."""
    m = re.search(rf'const {name}: &str = "(.*?)";\n', source, re.DOTALL)
    if not m:
        raise SystemExit(f"Prompt {name} nicht in {CLASSIFY_RS} gefunden")
    raw = m.group(1).replace("\\\n", "")  # Rust-Zeilenfortsetzung: Backslash + Zeilenumbruch faellt weg
    return raw.replace("\\n", "\n").replace('\\"', '"').replace("\\\\", "\\")


def prompts() -> tuple[str, str]:
    src = CLASSIFY_RS.read_text(encoding="utf-8")
    system = rust_const("SYSTEM", src)
    sensitive = rust_const("SENSITIVE_PROBE", src)
    # Schutz gegen stilles Auseinanderlaufen: der Prompt muss die Produktionsregeln enthalten.
    assert system.startswith("Klassifiziere den Text"), "SYSTEM-Prompt falsch gelesen"
    for c in CLASSES:
        assert f"{c}:" in system, f"Klasse {c} fehlt im gelesenen SYSTEM-Prompt"
    return system, sensitive


@dataclass(frozen=True)
class Case:
    case_id: str
    a: str
    b: str
    text: str


def load_cases(path: Path) -> list[Case]:
    """Abschnitte `## <id>: A vs B` mit einem eingezaeunten Textblock darunter."""
    cases: list[Case] = []
    blocks = re.split(r"^## ", path.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]
    for block in blocks:
        head, _, rest = block.partition("\n")
        m = re.match(r"(\S+):\s*(\w+)\s+vs\s+(\w+)", head.strip())
        body = re.search(r"```\n(.*?)```", rest, re.DOTALL)
        if not m or not body:
            continue
        cases.append(Case(m.group(1), m.group(2), m.group(3), body.group(1).strip()))
    return cases


def ask(prompt: str, url: str, model: str, timeout: float = 120) -> str:
    body = json.dumps({
        "model": model, "prompt": prompt, "stream": False, "think": False,
        "options": {"num_predict": MAX_TOKENS, "temperature": 0, "seed": 0},
    }).encode("utf-8")
    req = urllib.request.Request(url.rstrip("/") + "/api/generate", data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return str(json.loads(resp.read().decode("utf-8", "replace")).get("response", ""))


def parse_class(raw: str) -> str | None:
    """Wie `parse_answer` in classify.rs: JSON `class`, sonst das nackte Wort. None = unsicher."""
    raw = raw.strip()
    candidates = [raw]
    start, end = raw.find("{"), raw.rfind("}")
    if 0 <= start < end:
        candidates.insert(0, raw[start:end + 1])
    for cand in candidates:
        try:
            got = json.loads(cand).get("class")
        except (ValueError, AttributeError):
            got = None
        if isinstance(got, str):
            word = got
            break
    else:
        word = raw.strip(' \t\n"\'`.,;:!?*')
    for c in CLASSES:
        if word.lower() == c.lower():
            return c
    return None


def classify_prompt(system: str, text: str, hint: str | None = None) -> str:
    text = text.replace("<<<", "< < <").replace(">>>", "> > >")
    lead = f"Grobe Vorpruefung: {hint}\n" if hint else ""
    return f"{system}\n\n{lead}Text:\n<<<\n{text}\n>>>\nAntwort:"


def coarse(text: str, sensitive_prompt: str, url: str, model: str) -> str:
    """Grobe Stufe: dieselbe Ja/Nein-Frage, die der Klassifizierer schon als zweite Stimme nutzt."""
    raw = ask(f"{sensitive_prompt}\n\nText:\n<<<\n{text}\n>>>\nAntwort:", url, model)
    try:
        start, end = raw.find("{"), raw.rfind("}")
        val = json.loads(raw[start:end + 1]).get("sensitive")
    except (ValueError, AttributeError):
        val = None
    if val is True:
        return "enthaelt Geschaeftszahlen, Kundenbezug oder personenbezogene Daten"
    if val is False:
        return "keine Geschaeftszahlen, kein Kundenbezug, keine personenbezogenen Daten"
    return "unklar"


def run(cases: list[Case], mode: str, url: str, model: str) -> dict:
    system, sensitive = prompts()
    rows, lat = [], []
    for i, case in enumerate(cases, 1):
        t0 = time.perf_counter()
        hint = coarse(case.text, sensitive, url, model) if mode == "coarse" else None
        raw = ask(classify_prompt(system, case.text, hint), url, model)
        lat.append((time.perf_counter() - t0) * 1000)
        got = parse_class(raw)
        rows.append({"id": case.case_id, "pair": f"{case.a} vs {case.b}", "got": got})
        print(f"\r{i}/{len(cases)}", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    in_pair = sum(1 for r in rows if r["got"] in {*r["pair"].split(" vs ")})
    return {
        "mode": mode, "n": len(rows),
        "in_pair": in_pair,
        "uncertain": sum(1 for r in rows if r["got"] is None),
        "median_ms": round(statistics.median(lat)),
        "dist": {c: sum(1 for r in rows if r["got"] == c) for c in CLASSES},
        "rows": rows,
    }


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", default=str(ROOT / "h14-streit.md"))
    ap.add_argument("--mode", choices=("single", "coarse"), default="single")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default="gemma4:e4b")
    ap.add_argument("--url", default="http://10.0.2.100:11434")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv[1:])

    cases = load_cases(Path(args.file))
    if args.limit:
        cases = cases[:args.limit]
    if not cases:
        raise SystemExit("Keine Faelle gelesen")
    out = run(cases, args.mode, args.url, args.model)
    if args.json:
        print(json.dumps(out, ensure_ascii=False))
    else:
        print(f"{out['mode']}: n={out['n']} im Paar={out['in_pair']} unsicher={out['uncertain']} "
              f"median={out['median_ms']} ms  {out['dist']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
