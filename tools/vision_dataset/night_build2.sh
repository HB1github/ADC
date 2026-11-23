#!/usr/bin/env bash
# Zusatz-Datensaetze: v7 (cls, 60 Familien), v8 (det objects, Seed 21, 640 px)
set -u
cd "$(dirname "$0")"; H=$HOME; LOG=$H/adc-nacht2.log
python3 make_dataset_v3.py --out $H/adc-vision-data-v7 --train-fam 60 --per-fam 7 --val-fam 5 --val-per 20 --test-fam 5 --test-per 20 --with-negatives --workers 6 --seed 11 --zip >> $LOG 2>&1
python3 verify_datasets.py $H/adc-vision-data-v7 >> $LOG 2>&1
python3 make_detection_dataset_v2.py --mode objects --out $H/adc-vision-det-v8 --train 2200 --val 400 --test 400 --size 640 --workers 6 --seed 21 --zip >> $LOG 2>&1
python3 verify_datasets.py $H/adc-vision-det-v8 >> $LOG 2>&1
touch $H/adc-nacht2.fertig
