#!/usr/bin/env python3
"""Holdout gegen die volle Pipeline (AK-O).

Schickt jede Zeile eines Fallsets ({id,label,text}) durch `adc-core` und schreibt
das Ergebnis als [{id,label,pred}] im Format von `tests/benchmark/gate_classify.py`.

Aufruf:
  tools/holdout_pipeline.py --cases F --out E --rules
  tools/holdout_pipeline.py --cases F --out E --db D --key K --vm [--gate]

  --rules   nur deterministische Regeln (`adc-core classify-rules`), kein Audit, kein Modell
  default   volle Pipeline (`adc-core classify`: Regeln + Probes + Router-Modell), braucht DB + Audit-Key
  --vm      jeden Aufruf per SSH in der VM ausfuehren. PFLICHT fuer die volle Pipeline: der Router
            erlaubt nur den Endpoint http://10.0.2.100:11434 (HOST_OLLAMA), der vom Host aus nicht
            erreichbar ist - ein Host-Lauf endet still mit "Restricted/model_failed".
  --gate    danach `gate_classify.py` auf das Ergebnis anwenden (Exit-Code wird durchgereicht)

Ein fehlgeschlagener Fall bricht den Lauf ab: ein Holdout wird einmal gemessen, ein
Teilergebnis ist wertlos.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

from audit_guard import require_eval_db

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "tests" / "benchmark" / "gate_classify.py"
HOST_OLLAMA = "http://10.0.2.100:11434"
# Bereits gemessene oder als Dev-Set kontaminierte Holdouts (Dateinamen in tests/benchmark/).
CONSUMED = {
    "cases_classify_holdout.jsonl",
    "cases_classify_holdout2.jsonl",
    "cases_classify_holdout3.jsonl",
    "cases_classify_holdout4.jsonl",
    "cases_classify_holdout5.jsonl",
}


def ssh_prefix():
    key = Path.home() / ".ssh" / "adc_vm_key"
    return [
        "ssh", "-i", str(key), "-p", "2223",
        "-o", "ConnectTimeout=5", "-o", "BatchMode=yes",
        "deb@127.0.0.1",
    ]


def call(cmd, text, timeout=300):
    try:
        r = subprocess.run(cmd, input=text, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, f"Zeitueberschreitung nach {timeout}s", {}
    if r.returncode != 0:
        return None, (r.stderr or r.stdout).strip(), {}
    try:
        d = json.loads(r.stdout)
        extra = {k: d[k] for k in ("rule", "reason", "model", "tier") if k in d}
        return d["class"], None, extra
    except (ValueError, KeyError) as e:
        return None, f"unparsbare Ausgabe: {e}: {r.stdout[:200]}", {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rules", action="store_true")
    ap.add_argument("--vm", action="store_true")
    ap.add_argument("--db")
    ap.add_argument("--key")
    ap.add_argument("--ollama", default=HOST_OLLAMA)
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--binary", default=str(ROOT / "target" / "debug" / "adc-core"))
    ap.add_argument("--allow-consumed", action="store_true")
    a = ap.parse_args()

    if not a.rules and not (a.db and a.key):
        sys.exit("volle Pipeline braucht --db und --key (oder --rules fuer den Regellauf)")
    if not a.rules:
        require_eval_db(a.db)
    if not a.rules and not a.vm:
        sys.exit(
            "volle Pipeline nur mit --vm: der Router erlaubt ausschliesslich "
            f"{HOST_OLLAMA}, vom Host aus endet der Lauf still mit 'Restricted/model_failed'."
        )
    if not a.rules and a.ollama != HOST_OLLAMA:
        sys.exit(f"--ollama muss {HOST_OLLAMA} sein (Endpoint-Allowlist des Routers)")
    try:
        if a.vm:
            subprocess.run(
                ssh_prefix() + ["test -x " + a.binary],
                input="", capture_output=True, text=True, timeout=15,
            )
        else:
            subprocess.run([a.binary, "classify-rules"], input="", capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as e:
        sys.exit(f"adc-core nicht ausfuehrbar ({a.binary}): {e}")
    stem = Path(a.cases).name
    if stem in CONSUMED and not a.allow_consumed:
        sys.exit(
            f"{a.cases} ist ein verbrauchtes Holdout ({', '.join(sorted(CONSUMED))}). "
            "Fuer ein Gate ein neues, versiegeltes Set verwenden; nur fuer einen bewussten "
            "Regressionslauf --allow-consumed setzen."
        )
    if re.search(r"holdout\d*\.jsonl$", stem) and not a.allow_consumed:
        print(
            f"Hinweis: {stem} klingt nach einem Holdout. Vor der Messung versiegeln "
            "(tools/holdout-seal.sh); der Lauf zaehlt nur einmal.",
            file=sys.stderr,
        )

    cases = [json.loads(line) for line in Path(a.cases).read_text().splitlines() if line.strip()]
    pre = ssh_prefix() if a.vm else []
    rows = []
    for i, c in enumerate(cases, 1):
        if a.rules:
            base = [a.binary, "classify-rules"]
        else:
            base = [
                a.binary, "classify",
                "--db", a.db, "--audit-key-file", a.key,
                "--actor", "holdout", "--run-id", f"holdout-{c['id']}",
                "--ollama", a.ollama,
            ]
        cmd = pre + base if a.vm else base
        pred, err, extra = call(cmd, c["text"])
        if err:
            sys.exit(f"Fall {c['id']} fehlgeschlagen, Lauf abgebrochen: {err}")
        rows.append({"id": c["id"], "label": c["label"], "pred": pred, **extra})
        if i % 25 == 0:
            print(f"{i}/{len(cases)}", file=sys.stderr)

    Path(a.out).write_text(json.dumps(rows, indent=1) + "\n")
    hit = sum(1 for r in rows if r["label"] == r["pred"])
    print(f"{len(rows)} Faelle, exakt {hit} ({hit / len(rows):.1%}), geschrieben: {a.out}")

    if not a.rules and all(r["pred"] == "Restricted" for r in rows):
        print(
            "WARNUNG: alle Faelle Restricted - typisch fuer model_failed. "
            "Prüfen: adc-core classify --ollama ... direkt in der VM, Agent/Audit-Key, Ollama-Log.",
            file=sys.stderr,
        )

    if a.gate:
        sys.exit(subprocess.run([sys.executable, str(GATE), a.out]).returncode)


if __name__ == "__main__":
    main()
