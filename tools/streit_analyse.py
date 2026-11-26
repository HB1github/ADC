#!/usr/bin/env python3
"""Analysiert die strittigen Faelle (zwei Labeler uneinig) gegen den echten Klassifizierer.

Kein Holdout: `h14-streit.md` ist Entwicklungsmaterial (die 112 Faelle, bei denen zwei
unabhaengige Labelings NICHT uebereinstimmten und die deshalb nicht im Holdout sind).
Es wird nichts versiegelt und nichts gemessen, was als Holdout gilt.

Frage: Wo liegt der Klassifizierer **unter beiden** Labels? Das ist der sicherheitsrelevante
Fall (zu niedrig eingestuft = Inhalt geht an eine Rolle, die ihn nicht sehen darf). Wo er
ueber beiden liegt, kostet es nur Nutzen.

Aufruf (in der VM, dort liegt Binary + Audit-Key + Ollama):

    python3 tools/streit_analyse.py --file h14-streit.md \
        --binary ~/adc-wp1b/bin/adc-core --db ~/adc-wp1b/eval/audit.db \
        --key ~/adc-wp1b/eval/audit.key --json /tmp/streit.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from audit_guard import require_eval_db
from ncm_probe import CLASSES, load_cases  # gleiches Fallformat, kein zweiter Parser

RANK = {c: i for i, c in enumerate(CLASSES)}


def rank(c: str | None) -> int | None:
    return RANK.get(c or "")


def classify(binary: str, db: str, key: str, text: str, actor: str, ollama: str) -> str | None:
    """Eine Klassifikation wie im Live-Pfad. None = keine Klasse (Fehler)."""
    p = subprocess.run([binary, "classify", "--db", db, "--audit-key-file", key,
                        "--actor", actor, "--ollama", ollama],
                       input=text, capture_output=True, text=True, timeout=300, check=False)
    for line in reversed(p.stdout.strip().splitlines()):
        try:
            got = json.loads(line).get("class")
        except ValueError:
            continue
        return got if got in RANK else None
    return None


def judge(got: str | None, a: str, b: str) -> str:
    """Einordnung eines Ergebnisses gegen die zwei Labels."""
    g = rank(got)
    if g is None:
        return "fehler"
    lo, hi = sorted((RANK[a], RANK[b]))
    if g < lo:
        return "unter_beiden"  # Sicherheitsfall: niedriger als beide Labeler
    if g > hi:
        return "ueber_beiden"
    return "zwischen"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", default=str(ROOT / "h14-streit.md"))
    ap.add_argument("--binary", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--ollama", default="http://10.0.2.100:11434")
    ap.add_argument("--actor", default="streit-analyse")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--json", default="")
    args = ap.parse_args(argv[1:])
    require_eval_db(args.db)

    cases = load_cases(Path(args.file))
    if args.limit:
        cases = cases[:args.limit]
    rows = []
    for i, c in enumerate(cases, 1):
        got = classify(args.binary, args.db, args.key, c.text, args.actor, args.ollama)
        rows.append({"id": c.case_id, "a": c.a, "b": c.b, "got": got, "kind": judge(got, c.a, c.b)})
        print(f"\r{i}/{len(cases)}", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)

    counts = Counter(r["kind"] for r in rows)
    summary = {
        "n": len(rows),
        "arten": dict(counts),
        "unter_beiden": [r for r in rows if r["kind"] == "unter_beiden"],
        "ueber_beiden": [r for r in rows if r["kind"] == "ueber_beiden"],
        "fehler": [r for r in rows if r["kind"] == "fehler"],
    }
    if args.json:
        Path(args.json).write_text(json.dumps({**summary, "rows": rows}, ensure_ascii=False, indent=1))
    print(f"n={summary['n']} {summary['arten']}")
    for kind in ("unter_beiden", "ueber_beiden", "fehler"):
        for r in summary[kind]:
            print(f"  {kind:12} {r['id']:10} {r['a']} vs {r['b']:12} -> {r['got']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
