#!/usr/bin/env bash
# Versiegelt ein Holdout-Fallset vor der Messung (ADR-0025): Hash, Anzahl, Verteilung,
# Zeitstempel und Git-Stand in eine Seal-Datei. Die Messung selbst macht
# tools/holdout_pipeline.py.
#
# Aufruf: tools/holdout-seal.sh <faelle.jsonl> --seal <seal.md>
# Bricht ab, wenn die Seal-Datei schon existiert (ein Holdout wird einmal versiegelt).
set -euo pipefail
CASES=${1:?Aufruf: tools/holdout-seal.sh <faelle.jsonl> --seal <seal.md>}
shift
SEAL=
while [ $# -gt 0 ]; do
  case "$1" in
    --seal) SEAL=${2:?--seal braucht einen Pfad}; shift 2;;
    *) echo "unbekannte Option: $1" >&2; exit 2;;
  esac
done
[ -n "$SEAL" ] || { echo "--seal fehlt" >&2; exit 2; }
[ -f "$CASES" ] || { echo "Fallsatz fehlt: $CASES" >&2; exit 2; }
[ -e "$SEAL" ] && { echo "Seal existiert bereits: $SEAL (ein Holdout wird einmal versiegelt)" >&2; exit 3; }

python3 - "$CASES" <<'PY' || exit 4
import json, sys
p = sys.argv[1]
rows = [json.loads(l) for l in open(p) if l.strip()]
if not rows:
    sys.exit("Fallsatz ist leer")
need = {"id", "label", "text"}
allowed = {"Public", "Internal", "Confidential", "Restricted", "Secret"}
ids = [r.get("id") for r in rows]
if any(not isinstance(i, str) or not i for i in ids):
    sys.exit("jeder Fall braucht eine nicht-leere id")
if len(set(ids)) != len(ids):
    sys.exit("ids sind nicht eindeutig")
for r in rows:
    if not need <= r.keys():
        sys.exit(f"Fall {r.get('id')}: Pflichtfelder {sorted(need)} fehlen")
    if r["label"] not in allowed:
        sys.exit(f"Fall {r['id']}: unbekanntes Label {r['label']}")
PY

sha=$(sha256sum "$CASES" | cut -d' ' -f1)
count=$(grep -c . "$CASES")
dist=$(python3 -c '
import json,sys,collections
c=collections.Counter(json.loads(l)["label"] for l in open(sys.argv[1]) if l.strip())
print(", ".join(f"{k} {v}" for k,v in sorted(c.items())))' "$CASES")
commit=$(git rev-parse --short HEAD 2>/dev/null || echo "kein-git")

cat > "$SEAL" <<EOF
# Holdout-Seal: $(basename "$CASES")

- Datum: $(date -Is)
- Git-Stand: \`$commit\`
- Datei: \`$CASES\`
- sha256: \`$sha\`
- Faelle: $count
- Verteilung: $dist

## Vorab festgelegt

- Auswertung: \`tools/holdout_pipeline.py --cases $CASES --out <ergebnis>.json --db <db> --key <key> --vm --gate\`
- Gate: \`tests/benchmark/gate_classify.py\` unveraendert (Sicherheits-Gate: nie-unter-Soll C/R/S >= 99 %,
  obere 95-%-Clopper-Pearson-Schranke <= 2 %, Secret-Unterschreitung 0).
- Modell/Pipeline: aktuelles \`~/adc-wp1b/bin/adc-core\`, Router-Default \`gemma4:e4b\` (ADR-0031).
- Messung genau einmal. Nach der Messung wird diese Datei nicht mehr geaendert.
EOF

echo "versiegelt: $SEAL"
echo "sha256: $sha"
echo "Faelle: $count ($dist)"
