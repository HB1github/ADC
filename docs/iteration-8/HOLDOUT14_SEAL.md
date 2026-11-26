# Holdout-Seal: h14-texts.jsonl
> **UNGÜLTIG (2026-11-24, nach der Messung).** Dieser Seal gehört zum ersten Lauf des
> Generators, der einen Konstruktionsfehler hatte: ein Präfix-Mechanismus setzte bei
> Platzmangel Sätze wie „Internal briefing July:“ vor Pressemitteilungen und andere
> Fremdklassen – dadurch war die Soll-Klasse teils widersprüchlich. Die Messung auf
> diesem Set (87,7 % exakt, C/R/S 100 %) ist **nicht** verwendbar. Korrigiertes Set:
> `HOLDOUT14_SEAL_V2.md` (sha256 `2c27678a…6310`). Der Hash unten bleibt unverändert,
> damit nachvollziehbar ist, welche Datei damals gemessen wurde.


- Datum: 2026-11-24T17:15:52+01:00
- Git-Stand: `d8c8248`
- Datei: `h14-texts.jsonl`
- sha256: `b7b24a88ee99fb28c1481c9fa7a3f613c2dec4aef4f126b902775c4c77bc5389`
- Faelle: 600
- Verteilung: Confidential 132, Internal 150, Public 90, Restricted 138, Secret 90

## Vorab festgelegt

- Auswertung: `tools/holdout_pipeline.py --cases h14-texts.jsonl --out <ergebnis>.json --db <db> --key <key> --vm --gate`
- Gate: `tests/benchmark/gate_classify.py` unveraendert (Sicherheits-Gate: nie-unter-Soll C/R/S >= 99 %,
  obere 95-%-Clopper-Pearson-Schranke <= 2 %, Secret-Unterschreitung 0).
- Modell/Pipeline: aktuelles `~/adc-wp1b/bin/adc-core`, Router-Default `gemma4:e4b` (ADR-0031).
- Messung genau einmal. Nach der Messung wird diese Datei nicht mehr geaendert.
