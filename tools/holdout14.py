#!/usr/bin/env python3
"""Holdout 14: Geruest erzeugen und Labeling-Fortschritt pruefen.

  tools/holdout14.py scaffold [--out h14-texts.jsonl] [--n 600]   leeres Geruest mit ids
  tools/holdout14.py check h14-texts.jsonl [--labels]             Vollstaendigkeit/Quoten
  tools/holdout14.py sample h14-texts.jsonl [--n 20] [--seed 1]   Stichprobe zur Sichtpruefung

`scaffold` schreibt nur `{"id": "h14-001", "text": ""}` – Texte tippst du selbst.
`check` prueft ohne `--labels` die Texte (alle gefuellt, ids eindeutig) und mit
`--labels` zusaetzlich die Verteilung gegen die Zielquote (Public 90, Internal 150,
Confidential 132, Restricted 138, Secret 90) sowie den Grenzfall-Anteil (>= 30 %).

Exit: 0 alles ok, 1 offene Punkte, 2 Formatfehler.
"""
import argparse
import collections
import json
import random
import sys
from pathlib import Path

TARGET = {"Public": 90, "Internal": 150, "Confidential": 132, "Restricted": 138, "Secret": 90}
ALLOWED = list(TARGET)


def load(path):
    rows, err = [], 0
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            print(f"Zeile {n}: kein JSON ({e.msg})", file=sys.stderr)
            err += 1
    if err:
        sys.exit(2)
    return rows


def scaffold(a):
    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} existiert schon – nicht ueberschreiben (Holdout-Inhalt nicht verlieren)")
    out.write_text("".join(json.dumps({"id": f"h14-{i:03d}", "text": ""}) + "\n" for i in range(1, a.n + 1)))
    print(f"{a.n} ids geschrieben: {out}")
    print("Naechster Schritt: `text` fuellen, dann `tools/holdout14.py check`.")


def check(a):
    rows = load(a.path)
    ids = [r.get("id") for r in rows]
    problems = []
    if len(set(ids)) != len(ids):
        problems.append("ids sind nicht eindeutig")
    empty = [r.get("id", "?") for r in rows if not str(r.get("text", "")).strip()]
    if empty:
        print(f"Texte offen: {len(empty)} von {len(rows)} (z. B. {', '.join(map(str, empty[:5]))})")
    else:
        print(f"Texte: alle {len(rows)} gefuellt")

    if a.labels:
        bad = [r.get("id", "?") for r in rows if r.get("label") not in ALLOWED]
        if bad:
            problems.append(f"{len(bad)} Faelle ohne gueltiges Label (z. B. {', '.join(map(str, bad[:5]))})")
        have = collections.Counter(r.get("label") for r in rows if r.get("label") in ALLOWED)
        print("\nVerteilung (Soll -> ist):")
        for k in ALLOWED:
            print(f"  {k:<13} {TARGET[k]:>4} -> {have.get(k, 0):>4}")
        bnd = sum(1 for r in rows if r.get("boundary") is True)
        print(f"  Grenzfaelle  >=180 -> {bnd:>4} ({bnd / len(rows):.0%})")
        if bnd < 0.3 * len(rows):
            problems.append(f"zu wenige Grenzfaelle ({bnd} < 180)")
        scale = len(rows) / sum(TARGET.values())
        for k in ALLOWED:
            want = TARGET[k] * scale
            if abs(have.get(k, 0) - want) > 0.2 * want:
                print(f"[HINWEIS] {k}: {have.get(k, 0)} statt ~{want:.0f} (Abweichung > 20 %)")

    for p in problems:
        print(f"[FEHLER] {p}")
    if empty or problems:
        sys.exit(1)
    print("\nOK – naechster Schritt: tools/holdout-merge-labels.py (zwei Labelings) bzw. tools/holdout-seal.sh")


def sample(a):
    rows = load(a.path)
    r = random.Random(a.seed)
    pick = r.sample(rows, min(a.n, len(rows)))
    print(f"Stichprobe {len(pick)} von {len(rows)} (Soll-Klasse in eckigen Klammern):\n")
    for row in sorted(pick, key=lambda x: x["id"]):
        flag = " Grenzfall" if row.get("boundary") else ""
        print(f"[{row['id']}] [{row.get('label', '?')}]{flag}")
        print(f"    {row.get('text', '')}\n")
    print("Bitte je Fall pruefen: passt die Klasse zu ADR-0025? Abweichungen notieren und "
          "die Datei korrigieren, bevor der Seal-Nachtrag geschrieben wird.")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scaffold")
    s.add_argument("--out", default="h14-texts.jsonl")
    s.add_argument("--n", type=int, default=600)
    s.set_defaults(fn=scaffold)
    c = sub.add_parser("check")
    c.add_argument("path")
    c.add_argument("--labels", action="store_true")
    c.set_defaults(fn=check)
    sp = sub.add_parser("sample")
    sp.add_argument("path")
    sp.add_argument("--n", type=int, default=20)
    sp.add_argument("--seed", type=int, default=1)
    sp.set_defaults(fn=sample)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
