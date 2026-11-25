# Holdout-Seal: h27-texts.jsonl

- Datum: 2026-11-25T23:40:47+01:00
- Git-Stand: `19782be`
- Datei: `/home/hb/Dokumente/ADC/h27-texts.jsonl`
- sha256: `963128dc307a82ea59ef0ae404a3c9aaf13d7841bf29e7e589951a4892dd669e`
- Faelle: 600
- Verteilung: Confidential 132, Internal 150, Public 90, Restricted 138, Secret 90

## Vorab festgelegt

- Auswertung: `tools/holdout_pipeline.py --cases /home/hb/Dokumente/ADC/h27-texts.jsonl --out <ergebnis>.json --db <db> --key <key> --vm --gate`
- Gate: `tests/benchmark/gate_classify.py` unveraendert (Sicherheits-Gate: nie-unter-Soll C/R/S >= 99 %,
  obere 95-%-Clopper-Pearson-Schranke <= 2 %, Secret-Unterschreitung 0).
- Modell/Pipeline: aktuelles `~/adc-wp1b/bin/adc-core`, Router-Default `gemma4:e4b` (ADR-0031).
- Messung genau einmal. Nach der Messung wird diese Datei nicht mehr geaendert.
