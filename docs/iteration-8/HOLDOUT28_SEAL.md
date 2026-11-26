# Holdout-Seal: h28-texts.jsonl

- Datum: 2026-11-26T02:46:59+01:00
- Git-Stand: `3dd2b57`
- Datei: `/home/hb/Dokumente/ADC/h28-texts.jsonl`
- sha256: `c5ba271448c33368bf79e8f8aa86a8c9cd5d3fa1b9ee8841eda99ff669fa2e2f`
- Faelle: 600
- Verteilung: Confidential 132, Internal 150, Public 90, Restricted 138, Secret 90

## Vorab festgelegt

- Auswertung: `tools/holdout_pipeline.py --cases /home/hb/Dokumente/ADC/h28-texts.jsonl --out <ergebnis>.json --db <db> --key <key> --vm --gate`
- Gate: `tests/benchmark/gate_classify.py` unveraendert (Sicherheits-Gate: nie-unter-Soll C/R/S >= 99 %,
  obere 95-%-Clopper-Pearson-Schranke <= 2 %, Secret-Unterschreitung 0).
- Modell/Pipeline: aktuelles `~/adc-wp1b/bin/adc-core`, Router-Default `gemma4:e4b` (ADR-0031).
- Messung genau einmal. Nach der Messung wird diese Datei nicht mehr geaendert.
