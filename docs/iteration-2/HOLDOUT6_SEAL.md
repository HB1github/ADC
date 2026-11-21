# Holdout 6 - Versiegelung (vor der Messung)

Stand 2026-11-21. Datei liegt ausserhalb des Repos (`/home/hb/adc-sealed/`, chmod 600) und wurde vom Entwickler (Claude) nicht gelesen.

| Datei | SHA-256 |
|---|---|
| holdout6_with_labels.jsonl (367 Faelle) | `a886cdf78189e807999d6c805d2cee986a2ef4da0958ade366e9caac90fb8cf1` |
| holdout6_unlabeled.jsonl | `addb19db66761998827bce1ad9abce3dbd4d4029b9b55044822897b42c8138d2` |

Eingefrorener Regelstand: Commit `903ee80` (classify.rs unveraendert seit `ae52c9d`). Regel: Messung genau einmal auf diesem Stand; Aenderungen an Regeln/Prompt danach machen Holdout 6 zum Dev-Set. Zweiter Labeler (unabhaengig, nur Text) und Kappa siehe Ergebnisabschnitt in KLASSIFIZIERUNG_ERGEBNIS.md.

# Holdout 7 - Versiegelung (vor der Messung)

356 Faelle (Public 65 / Internal 73 / Confidential 75 / Restricted 69 / Secret 74), Ersteller nur ADR-0025, Datei ausserhalb des Repos, vom Entwickler nicht gelesen.

| Datei | SHA-256 |
|---|---|
| holdout7_with_labels.jsonl | `400f61ff3c660293714d50574fe635f437a06b74fb1198f1502f946357404d11` |
| holdout7_unlabeled.jsonl | `7498184330288519ee0b26bf4d23fdaf79db0ba202b595347532aef1fe420198` |

Eingefrorener Regelstand: Commit `8457fc6`, classify.rs sha256 `880ffb4504384445a836d6b16b41421487ac7c7e386d93ef433597ed43116f93` (unveraendert seit Holdout 6). Messung genau einmal.
