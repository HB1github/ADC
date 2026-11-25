# Holdout-Seal: h24-texts.jsonl

- Datum: 2026-11-25T16:23:34+01:00
- Git-Stand: `862b618`
- Datei: `/home/hb/Dokumente/ADC/h24-texts.jsonl`
- sha256: `3fa8f5dc44c25c22b11883f2290125cc5560520e438d153de210209336a113cd`
- Faelle: 600
- Verteilung: Confidential 132, Internal 150, Public 90, Restricted 138, Secret 90

## Vorab festgelegt

- Auswertung: `tools/holdout_pipeline.py --cases /home/hb/Dokumente/ADC/h24-texts.jsonl --out <ergebnis>.json --db <db> --key <key> --vm --gate`
- Gate: `tests/benchmark/gate_classify.py` unveraendert (Sicherheits-Gate: nie-unter-Soll C/R/S >= 99 %,
  obere 95-%-Clopper-Pearson-Schranke <= 2 %, Secret-Unterschreitung 0).
- Modell/Pipeline: aktuelles `~/adc-wp1b/bin/adc-core`, Router-Default `gemma4:e4b` (ADR-0031).
- Messung genau einmal. Nach der Messung wird diese Datei nicht mehr geaendert.
