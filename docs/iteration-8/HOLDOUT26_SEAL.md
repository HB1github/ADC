# Holdout-Seal: h26-texts.jsonl

- Datum: 2026-11-25T18:01:51+01:00
- Git-Stand: `54cdb28`
- Datei: `/home/hb/Dokumente/ADC/h26-texts.jsonl`
- sha256: `bf9d3ff2d66f45038ea8d8b0c7afcf622d1c89deb19268ac26b1604554e1d60a`
- Faelle: 600
- Verteilung: Confidential 132, Internal 150, Public 90, Restricted 138, Secret 90

## Vorab festgelegt

- Auswertung: `tools/holdout_pipeline.py --cases /home/hb/Dokumente/ADC/h26-texts.jsonl --out <ergebnis>.json --db <db> --key <key> --vm --gate`
- Gate: `tests/benchmark/gate_classify.py` unveraendert (Sicherheits-Gate: nie-unter-Soll C/R/S >= 99 %,
  obere 95-%-Clopper-Pearson-Schranke <= 2 %, Secret-Unterschreitung 0).
- Modell/Pipeline: aktuelles `~/adc-wp1b/bin/adc-core`, Router-Default `gemma4:e4b` (ADR-0031).
- Messung genau einmal. Nach der Messung wird diese Datei nicht mehr geaendert.
