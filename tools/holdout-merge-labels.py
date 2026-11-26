#!/usr/bin/env python3
"""Fuehrt zwei unabhaengige Labelings zu einem Holdout-Set zusammen (ADR-0025).

Aufruf:
  tools/holdout-merge-labels.py a.jsonl b.jsonl --out agreed.jsonl [--report streit.md] [--min-agreed 0.8]

Eingabe: JSONL mit {id, text, label, optional boundary}. Beide Dateien muessen dieselben
ids in derselben Reihenfolge und denselben text enthalten; nur `label` darf abweichen.
Ausgabe: `--out` enthaelt nur die uebereinstimmend gelabelten Faelle (Format wie
tools/holdout-seal.sh erwartet); `--report` listet die strittigen Faelle im Klartext.
Exit: 0 ok, 2 ids/text weichen ab, 3 zu wenige Uebereinstimmungen.
"""
import argparse
import collections
import json
import sys
from pathlib import Path

ALLOWED = ["Public", "Internal", "Confidential", "Restricted", "Secret"]


def load(path):
    rows = [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    for r in rows:
        r["label"] = str(r.get("label", "")).strip().capitalize()
        if r["label"] not in ALLOWED:
            print(f"{path}: Fall {r.get('id')} hat kein gueltiges Label ({r.get('label')!r})", file=sys.stderr)
            sys.exit(2)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", default="")
    ap.add_argument("--min-agreed", type=float, default=0.8)
    a = ap.parse_args()

    ra, rb = load(a.a), load(a.b)
    if len(ra) != len(rb):
        print(f"Anzahl weicht ab: {len(ra)} vs {len(rb)}", file=sys.stderr)
        sys.exit(2)
    for x, y in zip(ra, rb):
        if x["id"] != y["id"]:
            print(f"Reihenfolge/ids weichen ab: {x['id']} vs {y['id']}", file=sys.stderr)
            sys.exit(2)
        if x["text"] != y["text"]:
            print(f"Fall {x['id']}: text weicht ab (Falltexte muessen identisch sein)", file=sys.stderr)
            sys.exit(2)

    agreed, streit = [], []
    for x, y in zip(ra, rb):
        if x["label"] == y["label"]:
            row = {"id": x["id"], "label": x["label"], "text": x["text"]}
            if x.get("boundary") or y.get("boundary"):
                row["boundary"] = True
            agreed.append(row)
        else:
            streit.append((x, y))

    Path(a.out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in agreed))
    quote = len(agreed) / len(ra) if ra else 0
    print(f"{len(ra)} Faelle, {len(agreed)} uebereinstimmend ({quote:.1%}), {len(streit)} strittig")
    for lab in ALLOWED:
        print(f"  {lab:<13} {sum(1 for r in agreed if r['label'] == lab)}")

    if a.report:
        lines = [f"# Strittige Faelle ({len(streit)})", "",
                 f"Uebereinstimmung: {quote:.1%} von {len(ra)}. Diese Faelle sind **nicht** im Holdout.", ""]
        for x, y in streit:
            lines += [f"## {x['id']}: {x['label']} vs {y['label']}", "", "```", x["text"], "```", ""]
        Path(a.report).write_text("\n".join(lines))
        print(f"Bericht: {a.report}")

    if quote < a.min_agreed:
        print(f"zu wenige Uebereinstimmungen ({quote:.1%} < {a.min_agreed:.0%}) – Briefing/Beispiele schaerfen", file=sys.stderr)
        sys.exit(3)
    if len(agreed) < 300:
        print("weniger als 300 uebereinstimmende Faelle – fuer ein Gate zu klein", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()
