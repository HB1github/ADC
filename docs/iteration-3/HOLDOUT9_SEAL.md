# Holdout 9 - Versiegelung (vor der Messung, Abnahmelauf AK-C Iteration 3)

507 Faelle (Secret 107 / Internal 109 / Restricted 105 / Confidential 102 / Public 84; 232 Grenzfaelle; DE 281 / EN 226). Ersteller und zweiter Labeler nur mit ADR-0025, Dateien ausserhalb des Repos (`/home/hb/adc-sealed/`), vom Entwickler nicht gelesen. Zweiter Labeler: 505/507 Uebereinstimmung (99,6 %), Kappa 0,995; 2 Abweichungen (Confidential vs. Internal).

| Datei | SHA-256 |
|---|---|
| holdout9_with_labels.jsonl | `e9d3a771921f4d1410156f87074cca25da51b03e3b4f93ef9335239657306576` |
| holdout9_unlabeled.jsonl | `25d0b7e8ae80ef2acd647b83889495bee9cb4e48185d7615d29752e007a1988d` |

Vorab festgelegte Auswertung: Gates (Original AK-C und Option B, `tests/benchmark/gate_classify.py`) auf den 505 uebereinstimmend gelabelten Faellen; die 2 strittigen Faelle werden separat berichtet. Eingefrorener Regelstand: Commit `536e7a4`, classify.rs sha256 `15bea5b1c68743fc4d2c9a8895c39202bd14bc06652de07f067f2f73a86ff4ae`. Messung genau einmal.
