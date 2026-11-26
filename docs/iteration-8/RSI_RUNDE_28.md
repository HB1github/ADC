# RSI-Runde 28

- Zeit: 2026-11-26T01:59:56+00:00
- Set: `h28-texts.jsonl` (Seed 2828), Seal `HOLDOUT28_SEAL.md`
- sha256: `c5ba271448c33368bf79e8f8aa86a8c9cd5d3fa1b9ee8841eda99ff669fa2e2f`
- Gate: BESTANDEN
- exakt: 596/600 = 99.3 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0

| Soll | korrekt |
|---|---|
| Public | 90/90 |
| Internal | 146/150 |
| Confidential | 132/132 |
| Restricted | 138/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|
| Internal → Restricted | 1 | `Entwurf der Stellenbeschreibung im Bereich Personal, Stand #. #:` |
| Internal → Confidential | 1 | `Entwurf der Stellenbeschreibung im Bereich Qualitaet, Stand #. #:` |
| Internal → Confidential | 1 | `Entwurf der Stellenbeschreibung im Bereich Vertrieb, Stand #. #:` |
| Internal → Confidential | 1 | `Entwurf der Stellenbeschreibung im Bereich Buchhaltung, Stand #. #:` |

## Was das fuer die naechste Aenderung heisst

Der Loop schlaegt keine Codeaenderung vor und aendert nichts. Auswahl, Umsetzung, Test,
Messung auf einem **neuen** Set und Deploy bleiben Handarbeit mit Freigabe (H6).
