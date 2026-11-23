#!/usr/bin/env bash
# Nachrichtenueberblick (Host, Iteration 8): Schlagzeilen aus oeffentlichen RSS-Feeds (Tagesschau, DW, BBC) -> Agent `research`
# fasst lokal zusammen -> ~/Projekte/adc-research/nachrichten-<Zeit>/ueberblick.md. Aufruf: adc-news.sh [Anzahl je Feed, Standard 12]
set -euo pipefail
export ADC_NO_BRAIN=1  # oeffentliche Quellen: keine Second-Brain-Treffer einmischen
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
OUT=$HOME/Projekte/adc-research/nachrichten-$(date +%Y%m%dT%H%M%S)
python3 "$HERE/adc_websource.py" news --n "${1:-12}" --out "$OUT" > /dev/null
mapfile -t FILES < <(find "$OUT" -maxdepth 1 -name '*.md' | sort)
[ ${#FILES[@]} -gt 0 ] || { echo "Keine Feeds erreichbar."; exit 1; }
"$HERE/adc-task.sh" research "${FILES[@]}" | tee "$OUT/ueberblick.md"
echo "Ueberblick: $OUT/ueberblick.md" >&2
