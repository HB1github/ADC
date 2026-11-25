# RSI-Runde 21

- Zeit: 2026-11-25T10:34:07+00:00
- Set: `h21-texts.jsonl` (Seed 2121), Seal `HOLDOUT21_SEAL.md`
- sha256: `8515473200eadccef1f0fc49f8705775b08e8d8f0e3765b7e5ea7c390672df32`
- Gate: BESTANDEN
- exakt: 592/600 = 98.7 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0
- Audit: `rsi_round` seq 9432

| Soll | korrekt |
|---|---|
| Public | 89/90 |
| Internal | 143/150 |
| Confidential | 132/132 |
| Restricted | 138/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|
| Internal → Confidential | 2 | `Protokollnotiz zur Produktion:` |
| Internal → Confidential | 2 | `Protokollnotiz zur IT:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Qualitaet:` |
| Internal → Restricted | 1 | `Entwurf der Stellenbeschreibung im Bereich Personal, Stand #. #:` |
| Public → Internal | 1 | `Ankuendigung:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Einkauf:` |

## Was das fuer die naechste Aenderung heisst

Gemessen wurde die Wortabgrenzung aus [HOLDOUT21_VORBEREITUNG.md](HOLDOUT21_VORBEREITUNG.md):
Prozessbeschreibung ueber den Rechnungseingang ist Internal, eine Rechnung mit Betrag bleibt
Confidential. 592/600, 2 Fehler weniger als Runde 20, keine Unterschreitung.
Details: [HOLDOUT21_ERGEBNIS.md](HOLDOUT21_ERGEBNIS.md).
Restfehler: Modell hebt Protokollnotizen mit eingeschobenem Datum (`Betraege wurden am 3. Mai nicht
genannt`), ein Entwurf mit `Gehaltsband noch offen` und ein Ferienkurs-Hinweis.
