#!/usr/bin/env bash
# Recherche mit oeffentlichen Quellen (Host) und lokaler Zusammenfassung durch den Agenten `research` (Iteration 8).
# Aufruf: adc-research.sh "Thema" ["Wikipedia-Titel"]
# Ablauf: arXiv-Abstracts (bis 7) + Wikipedia-Artikel -> Markdown-Dateien in ~/Projekte/adc-research/<thema>-<Zeit>/ -> adc-task research
# -> ergebnis.md im selben Ordner. Die VM bekommt kein Internet; in Anfragen gehen nur Suchbegriffe, keine ADC-Daten.
set -euo pipefail
export ADC_NO_BRAIN=1  # oeffentliche Quellen: keine Second-Brain-Treffer einmischen
[ $# -ge 1 ] || { echo "Aufruf: $0 \"Thema\" [\"Wikipedia-Titel\"]"; exit 2; }
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
TOPIC=$1; WIKI=${2:-$1}
SLUG=$(printf '%s' "$TOPIC" | tr 'A-Z' 'a-z' | tr -c 'a-z0-9' '-' | sed 's/--*/-/g;s/^-//;s/-$//' | cut -c1-30)
OUT=$HOME/Projekte/adc-research/$SLUG-$(date +%Y%m%dT%H%M%S)
python3 "$HERE/adc_websource.py" arxiv "$TOPIC" --n 7 --out "$OUT" > /dev/null || echo "Hinweis: keine arXiv-Treffer"
python3 "$HERE/adc_websource.py" wikipedia "$WIKI" --out "$OUT" > /dev/null || echo "Hinweis: kein Wikipedia-Artikel"
mkdir -p "$OUT"
mapfile -t FILES < <(find "$OUT" -maxdepth 1 -name '*.md' | sort | head -10)
[ ${#FILES[@]} -gt 0 ] || { echo "Keine Quellen gefunden."; exit 1; }
echo "${#FILES[@]} Quellen in $OUT"
"$HERE/adc-task.sh" research "${FILES[@]}" | tee "$OUT/ergebnis.md"
