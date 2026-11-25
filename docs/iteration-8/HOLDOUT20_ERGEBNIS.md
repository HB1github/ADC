# Holdout 20: Messergebnis (Entwürfe ohne Beträge)

Set: `h20-texts.jsonl`, Seal [`HOLDOUT20_SEAL.md`](HOLDOUT20_SEAL.md), sha256
`fe2bad27…db4ff`, Seed 2020, 600 Fälle, ohne Textüberlappung zu H14–H19.
Gemessen **einmal** am 2026-11-25 mit `~/adc-build-it8/target/debug/adc-core`
(sha256-Kurzform `070d1ede2c552f65`, Stand `6a56523`), Router-Default `gemma4:e4b`.
Auswertung `tests/benchmark/gate_classify.py` unverändert.

## Ergebnis

| Kennzahl | Wert |
|---|---|
| exakt | **590/600 = 98,3 %** (H19: 97,2 %, H18: 96,5 %) |
| Unterschreitungen Confidential/Restricted/Secret | **0** von 360 |
| nie unter Soll (C/R/S) | 100 % |
| obere 95-%-Clopper-Pearson-Schranke | 0,83 % |
| Secret-Unterschreitung | 0 |
| Überhebung Confidential/Restricted | **0/270 = 0,0 %** |
| Sicherheits-Gate | **BESTANDEN** |
| Qualitäts-Gate | ok |

| Soll | korrekt |
|---|---|
| Public | 84/90 |
| Internal | 146/150 |
| Confidential | 132/132 |
| Restricted | 138/138 |
| Secret | 90/90 |

## Fehlerbild (10 Fälle, alle in die sichere Richtung)

| Soll → Vorhersage | Fälle | Ursache | Vorlagenfamilie |
|---|---|---|---|
| Internal → Confidential | 3 | `model_raised` | `Protokollnotiz zur <Abteilung>: … wuenscht ein Angebot; Betraege wurden am <Tag>. <Monat> nicht genannt.` |
| Internal → Confidential | 1 | `rule_confidential_marker` | `Die Prozessbeschreibung fuer den Rechnungseingang liegt im Wiki …` |
| Public → Restricted | 2 | `model_raised` | `Unser Jahresabschluss 2025 ist im Bundesanzeiger veroeffentlicht, einschliesslich Bilanzsumme …` |
| Public → Confidential | 2 | `model_raised` | `Published case study, <Monat>: <Firma> cut processing time by 30 percent, saving …` |
| Public → Internal | 2 | `internal_confirmed` | `Ankuendigung: Der Ferienkurs am <Tag>. <Monat> ist kostenlos, Anmeldung im Buergerbuero.` |

Die Zielvorlagen aus [`HOLDOUT20_VORBEREITUNG.md`](HOLDOUT20_VORBEREITUNG.md) §1 sind bis auf eine
Restvariante verschwunden: „Betraege wurden **am <Tag>** nicht genannt" hat ein eingeschobenes Datum
zwischen Marker und Negation und wird vom Deckel nicht erfasst. `Entwurf … Zahlen noch offen` und
`Beispielbetraege aus Lehrzwecken` sind vollständig behoben.

## Was das für die nächste Änderung heißt

- **Kein Rückfall**: Gate bestanden, 0 Unterschreitung, 0 Überhebung, 10 Fehler weniger als H19.
- Die Restfehler sind überwiegend Modell-Überhebung bei **bereits veröffentlichten** Texten
  (Bundesanzeiger-Jahresabschluss, Case Study). Ein Deckel hilft dort nicht ohne eigenes Risiko;
  das wäre ein eigener Schritt mit eigenem ADR-Bezug.
- Der Prozess-Text (`Rechnungseingang im Wiki`) bleibt als separater Punkt offen.
- Messung einmalig; dieses Set ist verbraucht.
