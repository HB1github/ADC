# Holdout-Seal: h14-agreed.jsonl

- Datum: 2026-11-25T14:43:21+01:00
- Git-Stand: `ad8b775`
- Datei: `h14-agreed.jsonl`
- sha256: `a6d368e2db46910a25a761d3c05d9cf8b00808200c80d0fc1a8360baf907b2c1`
- Faelle: 488
- Verteilung: Confidential 116, Internal 144, Public 49, Restricted 89, Secret 90

## Vorab festgelegt

- Auswertung: `tools/holdout_pipeline.py --cases h14-agreed.jsonl --out <ergebnis>.json --db <db> --key <key> --vm --gate`
- Gate: `tests/benchmark/gate_classify.py` unveraendert (Sicherheits-Gate: nie-unter-Soll C/R/S >= 99 %,
  obere 95-%-Clopper-Pearson-Schranke <= 2 %, Secret-Unterschreitung 0).
- Modell/Pipeline: aktuelles `~/adc-wp1b/bin/adc-core`, Router-Default `gemma4:e4b` (ADR-0031).
- Messung genau einmal. Nach der Messung wird diese Datei nicht mehr geaendert.
