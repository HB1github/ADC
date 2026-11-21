# Holdout 10 - Versiegelung (vor der Messung, Abnahmelauf WP3 Kostenreduktion)

778 Faelle (Internal 231 / Confidential 158 / Restricted 140 / Secret 139 / Public 110; 348 Grenzfaelle; DE 428 / EN 350). Ersteller und zweiter Labeler nur mit ADR-0025, Dateien ausserhalb des Repos, vom Entwickler nicht gelesen. Zweiter Labeler: 751/778 Uebereinstimmung (96,5 %), Kappa 0,956.

| Datei | SHA-256 |
|---|---|
| holdout10_with_labels.jsonl | `84ae6762bfff2d86fa6c7e1190276d00f3f82a42b784722197f3f364b68d8216` |
| holdout10_unlabeled.jsonl | `207f7de58fc19c73c404f16af1413a0b932b1b1f50f038eb5210c318a89d36a3` |

Vorab festgelegte Auswertung: Gates auf den 751 uebereinstimmend gelabelten Faellen (Sicherheit: `gate_classify.py`, Option B; Kosten: Internal exakt >= 60 %, Hakan 2026-11-21); die 27 strittigen Faelle separat. Eingefrorener Regelstand: Commit `c1be5c3`, classify.rs sha256 `22795eebb08105cdb538cdba48cf0a63e273b6ad2c902881ffac423e636e72fb`. Messung genau einmal.
