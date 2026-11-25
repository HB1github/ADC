# RSI-Runde 25

- Zeit: 2026-11-25T15:55:19+00:00
- Set: `h25-texts.jsonl` (Seed 2525), Seal `HOLDOUT25_SEAL.md`
- sha256: `353ac3a8d65c6aee9f18d232080732bed35c48b34ffa80b24da177e48e5634c3`
- Gate: BESTANDEN
- exakt: 596/600 = 99.3 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0

| Soll | korrekt |
|---|---|
| Public | 89/90 |
| Internal | 147/150 |
| Confidential | 132/132 |
| Restricted | 138/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|
| Internal → Confidential | 1 | `Protokollnotiz zur Personal:` |
| Public → Internal | 1 | `Ankuendigung:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Produktion:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Einkauf:` |

## Was das fuer die naechste Aenderung heisst

Der Loop schlaegt keine Codeaenderung vor und aendert nichts. Auswahl, Umsetzung, Test,
Messung auf einem **neuen** Set und Deploy bleiben Handarbeit mit Freigabe (H6).
