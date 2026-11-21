#!/usr/bin/env bash
# Erzeugt alle EVREN-Datensaetze in einem Lauf (nur Standardbibliothek + chromium). Ausgabe ausserhalb des Repos, Standard: $HOME
# Aufruf: bash tools/vision_dataset/build_all.sh [ZIELORDNER]
set -eu
OUT=${1:-$HOME}
cd "$(dirname "$0")"
command -v chromium >/dev/null || { echo "chromium fehlt"; exit 1; }
python3 make_dataset_v2.py --out "$OUT/adc-vision-data-v2" --train 400 --val 100 --test 100 --size 320 --workers 6 --seed 2 --zip
python3 make_detection_dataset.py --out "$OUT/adc-vision-det-v1" --train 2000 --val 400 --test 400 --size 320 --workers 6 --seed 3 --zip
echo "fertig: $OUT/adc-vision-data-v2.zip und $OUT/adc-vision-det-v1.zip"
