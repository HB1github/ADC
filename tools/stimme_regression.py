#!/usr/bin/env python3
"""Vergleicht zwei Klassifizierer-Binaries auf einer Fallliste im echten `classify`-Pfad.

Fuer Praezisionsproben einer einzelnen Modellstimme: erst laeuft das alte Binary auf allen
Faellen, dann das neue nur auf denen, bei denen das alte Ergebnis ueberhaupt von dieser Stimme
abhaengen *kann* (Grund in `--reason-prefix`). Das spart den Grossteil der Modellaufrufe, ohne
die Aussage zu schwaechen: wo die Stimme nicht entschieden hat, kann sie auch nichts aendern.

Ausgabe: Anzahl geaenderter Endklassen, Richtung (hoch/runter), Faelle unter dem Soll.

Aufruf (in der VM):
    python3 tools/stimme_regression.py --cases /tmp/subset.json \
        --old ~/adc-wp1b/bin/adc-core --new ~/adc-build-it8/target/release/adc-core \
        --db eval/audit.db --key eval/audit.key --json /tmp/reg.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from audit_guard import require_eval_db

RANK = {c: i for i, c in enumerate(["Public", "Internal", "Confidential", "Restricted", "Secret"])}


def classify(binary: str, db: str, key: str, text: str, actor: str, ollama: str,
             timeout: float) -> tuple[str | None, str | None]:
    p = subprocess.run([binary, "classify", "--db", db, "--audit-key-file", key,
                        "--actor", actor, "--ollama", ollama],
                       input=text, capture_output=True, text=True, timeout=timeout, check=False)
    for line in reversed(p.stdout.strip().splitlines()):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        cls = d.get("class")
        return (cls if cls in RANK else None), d.get("reason")
    return None, None


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--ollama", default="http://10.0.2.100:11434")
    ap.add_argument("--actor", default="stimme-regression")
    ap.add_argument("--reason-prefix", default="model_")
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--json", default="")
    args = ap.parse_args(argv[1:])
    require_eval_db(args.db)

    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    print(f"Faelle {len(cases)}", file=sys.stderr)

    def old_one(c):
        cls, reason = classify(args.old, args.db, args.key, c["text"], args.actor, args.ollama,
                              args.timeout)
        return {**{k: c.get(k) for k in ("id", "set", "label", "text")},
                "old": cls, "old_reason": reason}

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        old_rows = list(pool.map(old_one, cases))
    print(f"alt fertig ({len(old_rows)})", file=sys.stderr)

    affected = [r for r in old_rows if (r["old_reason"] or "").startswith(args.reason_prefix)]
    print(f"von der Stimme abhaengig: {len(affected)}", file=sys.stderr)
    def new_one(r):
        r["new"], r["new_reason"] = classify(args.new, args.db, args.key, r["text"], args.actor,
                                            args.ollama, args.timeout)
        return r

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(new_one, affected))
    print(f"neu fertig ({len(affected)})", file=sys.stderr)

    changed = [r for r in affected if r["old"] != r["new"]]
    down = [r for r in changed if RANK.get(r["new"] or "", 99) < RANK.get(r["old"] or "", -1)]
    below = [r for r in changed if (r["new"] or "") in RANK and (r["label"] in RANK)
             and RANK[r["new"]] < RANK[r["label"]]]
    summary = {
        "faelle": len(old_rows), "abhaengig": len(affected), "geaendert": len(changed),
        "runter": len(down), "unter_soll": len(below),
        "alt_gruende": dict(Counter(r["old_reason"] for r in old_rows)),
        "richtungen": dict(Counter(f"{r['old']}->{r['new']}" for r in changed)),
        "unter_soll_faelle": [{k: r[k] for k in ("set", "id", "label", "old", "new", "text")}
                              for r in below],
        "geaenderte_faelle": [{k: r[k] for k in ("set", "id", "label", "old", "new", "new_reason",
                                                "text")} for r in changed],
    }
    if args.json:
        Path(args.json).write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print(f"Faelle {summary['faelle']}, abhaengig {summary['abhaengig']}, "
          f"geaendert {summary['geaendert']}, runter {summary['runter']}, "
          f"unter Soll {summary['unter_soll']}")
    print("Richtungen:", summary["richtungen"])
    for r in below[:20]:
        print(f"  UNTER SOLL {r['set']} {r['id']} {r['label']} -> {r['new']} | {r['text'][:70]}")
    for r in changed[:25]:
        print(f"  {r['set']} {r['id']} {r['label']}: {r['old']} -> {r['new']} ({r['new_reason']})"
              f" | {r['text'][:60]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
