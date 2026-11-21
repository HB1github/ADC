# Holdout 6 - Versiegelung (vor der Messung)

Stand 2026-11-21. Datei liegt ausserhalb des Repos (`/home/hb/adc-sealed/`, chmod 600) und wurde vom Entwickler (Claude) nicht gelesen.

| Datei | SHA-256 |
|---|---|
| holdout6_with_labels.jsonl (367 Faelle) | `a886cdf78189e807999d6c805d2cee986a2ef4da0958ade366e9caac90fb8cf1` |
| holdout6_unlabeled.jsonl | `addb19db66761998827bce1ad9abce3dbd4d4029b9b55044822897b42c8138d2` |

Eingefrorener Regelstand: Commit `903ee80` (classify.rs unveraendert seit `ae52c9d`). Regel: Messung genau einmal auf diesem Stand; Aenderungen an Regeln/Prompt danach machen Holdout 6 zum Dev-Set. Zweiter Labeler (unabhaengig, nur Text) und Kappa siehe Ergebnisabschnitt in KLASSIFIZIERUNG_ERGEBNIS.md.
