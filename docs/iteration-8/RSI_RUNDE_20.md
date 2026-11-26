# RSI-Runde 20

- Zeit: 2026-11-25T09:24:59+00:00
- Set: `h20-texts.jsonl` (Seed 2020), Seal `HOLDOUT20_SEAL.md`
- sha256: `fe2bad275c7b682583c1bafb3aaed340854a330b1dea54b01a15e512774db4ff`
- Gate: BESTANDEN
- exakt: 590/600 = 98.3 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0

| Soll | korrekt |
|---|---|
| Public | 84/90 |
| Internal | 146/150 |
| Confidential | 132/132 |
| Restricted | 138/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|
| Internal → Confidential | 2 | `Protokollnotiz zur IT:` |
| Public → Confidential | 2 | `Published case study, #:` |
| Public → Restricted | 2 | `Unser Jahresabschluss # ist im Bundesanzeiger veroeffentlicht, einschl` |
| Public → Internal | 2 | `Ankuendigung:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Einkauf:` |
| Internal → Confidential | 1 | `Die Prozessbeschreibung fuer den Rechnungseingang liegt im Wiki; Aende` |

## Was das fuer die naechste Aenderung heisst

Gemessen wurde der erweiterte Deckel aus [HOLDOUT20_VORBEREITUNG.md](HOLDOUT20_VORBEREITUNG.md).
Ergebnis: 590/600, 10 Fehler weniger als Runde 19, keine Unterschreitung, Ueberhebung 0,0 %.
Details: [HOLDOUT20_ERGEBNIS.md](HOLDOUT20_ERGEBNIS.md).
Restfehler sind ueberwiegend Modell-Ueberhebung bei bereits veroeffentlichten Texten
(Bundesanzeiger-Jahresabschluss, Case Study) - dafuer waere ein anderer Hebel noetig als ein Deckel.
