# Holdout 21: Messergebnis (Prozesswissen über den Rechnungseingang)

Set: `h21-texts.jsonl`, Seal [`HOLDOUT21_SEAL.md`](HOLDOUT21_SEAL.md), sha256
`85154732…2df32`, Seed 2121, 600 Fälle, ohne Textüberlappung zu H14–H20.
Gemessen **einmal** am 2026-11-25 mit `~/adc-build-it8/target/debug/adc-core`
(sha256-Kurzform `7518e73b102d929d`, Stand `c61e20a`), Router-Default `gemma4:e4b`.
Auswertung `tests/benchmark/gate_classify.py` unverändert.

## Ergebnis

| Kennzahl | Wert |
|---|---|
| exakt | **592/600 = 98,7 %** (H20: 98,3 %, H19: 97,2 %) |
| Unterschreitungen Confidential/Restricted/Secret | **0** von 360 |
| nie unter Soll (C/R/S) | 100 % |
| obere 95-%-Clopper-Pearson-Schranke | 0,83 % |
| Secret-Unterschreitung | 0 |
| Überhebung Confidential/Restricted | **0/270 = 0,0 %** |
| Sicherheits-Gate | **BESTANDEN** |
| Qualitäts-Gate | ok |

| Soll | korrekt |
|---|---|
| Public | 89/90 |
| Internal | 143/150 |
| Confidential | 132/132 |
| Restricted | 138/138 |
| Secret | 90/90 |

## Fehlerbild (8 Fälle, alle in die sichere Richtung)

| Soll → Vorhersage | Fälle | Ursache | Vorlagenfamilie |
|---|---|---|---|
| Internal → Confidential | 6 | `model_raised` | `Protokollnotiz zur <Abteilung>: … wuenscht ein Angebot; Betraege wurden am <Tag>. <Monat> nicht genannt.` |
| Internal → Restricted | 1 | `model_raised` | `Entwurf der Stellenbeschreibung …: Gehaltsband noch offen …` |
| Public → Internal | 1 | `internal_confirmed` | `Ankuendigung: Der Ferienkurs am <Tag>. <Monat> ist kostenlos, Anmeldung im Buergerbuero.` |

Der Ziel-Fall aus [`HOLDOUT21_VORBEREITUNG.md`](HOLDOUT21_VORBEREITUNG.md) §1 ist behoben: keine
„Internal → Confidential"-Verwechslung der Prozessbeschreibung mehr. Alle sechs Internal→Confidential-Reste stecken im eingeschobenen Datum zwischen Marke und Negation
(`Betraege wurden **am 3. Mai** nicht genannt`).

## Was das für die nächste Änderung heißt

- **Kein Rückfall**: Gate bestanden, 0 Unterschreitung, 0 Überhebung, 2 Fehler weniger als H20.
- Nächster Kandidat (nicht in dieser Runde): die Negation im Deckel über ein eingeschobenes Datum
  hinweg erkennen, ohne `Betraege wurden am 3. Mai genannt` mitzunehmen.
- Messung einmalig; dieses Set ist verbraucht.
