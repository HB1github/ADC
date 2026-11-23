#!/usr/bin/env bash
# Nachtlauf: wartet auf v4, leitet v3 ab, erzeugt v5 (Objekte) und v6 (Szenen), prueft alles, protokolliert. Ausgabe in $HOME (ausserhalb des Repos).
set -u
cd "$(dirname "$0")"
H=$HOME; LOG=$H/adc-nacht.log
note() { echo "$(date +%H:%M) $*" | tee -a "$LOG"; }
while pgrep -f "[m]ake_dataset_v3.py" >/dev/null; do sleep 20; done
note "v4 fertig: $(tail -2 $H/adc-v4-erzeugung.log | tr '\n' ' ')"
python3 verify_datasets.py $H/adc-vision-data-v4 >> "$LOG" 2>&1 || note "v4 Pruefung: BEFUNDE"
rm -rf $H/adc-vision-data-v3 $H/adc-vision-data-v3.zip
python3 derive_subset.py $H/adc-vision-data-v4 $H/adc-vision-data-v3 ausweis,besprechungsnotiz,kreditkarte,lohnabrechnung,praesentationsfolie,rechnung,terminal_mit_zugangsdaten,vertrag v3 --zip >> "$LOG" 2>&1
python3 verify_datasets.py $H/adc-vision-data-v3 >> "$LOG" 2>&1 || note "v3 Pruefung: BEFUNDE"
note "v3 abgeleitet"
rm -rf $H/adc-vision-det-v5 $H/adc-vision-det-v5.zip
python3 make_detection_dataset_v2.py --mode objects --out $H/adc-vision-det-v5 --train 2200 --val 400 --test 400 --size 512 --workers 6 --seed 7 --zip >> "$LOG" 2>&1
python3 verify_datasets.py $H/adc-vision-det-v5 >> "$LOG" 2>&1 || note "v5 Pruefung: BEFUNDE"
note "v5 fertig"
rm -rf $H/adc-vision-det-v6 $H/adc-vision-det-v6.zip
python3 make_detection_dataset_v2.py --mode scene --out $H/adc-vision-det-v6 --train 2400 --val 400 --test 400 --size 640 --workers 6 --seed 9 --zip >> "$LOG" 2>&1
python3 verify_datasets.py $H/adc-vision-det-v6 >> "$LOG" 2>&1 || note "v6 Pruefung: BEFUNDE"
note "v6 fertig"
touch $H/adc-nacht.fertig
