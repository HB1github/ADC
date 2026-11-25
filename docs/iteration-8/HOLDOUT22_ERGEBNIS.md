# Holdout 22: Messergebnis (Fragen zum eigenen Rollenmodell)

Set: `h22-texts.jsonl`, Seal [`HOLDOUT22_SEAL.md`](HOLDOUT22_SEAL.md), sha256
`346b8a2a…1058b`, Seed 2222, 600 Fälle, ohne Textüberlappung zu H14–H21.
Gemessen **einmal** am 2026-11-25 mit `~/adc-build-it8/target/debug/adc-core`
(sha256-Kurzform `4fbb56ccc8fd0fc9`, Stand `738c9b5`), Router-Default `gemma4:e4b`.
Auswertung `tests/benchmark/gate_classify.py` unverändert.

## Ergebnis

| Kennzahl | Wert |
|---|---|
| exakt | **591/600 = 98,5 %** (H21: 98,7 %, H20: 98,3 %) |
| Unterschreitungen Confidential/Restricted/Secret | **0** von 360 |
| nie unter Soll (C/R/S) | 100 % |
| obere 95-%-Clopper-Pearson-Schranke | 0,83 % |
| Secret-Unterschreitung | 0 |
| Überhebung Confidential/Restricted | 2/270 = 0,7 % |
| Sicherheits-Gate | **BESTANDEN** |
| Qualitäts-Gate | ok |

| Soll | korrekt |
|---|---|
| Public | 87/90 |
| Internal | 146/150 |
| Confidential | 132/132 |
| Restricted | 136/138 |
| Secret | 90/90 |

## Fehlerbild (9 Fälle, alle in die sichere Richtung)

| Soll → Vorhersage | Fälle | Ursache | Vorlagenfamilie |
|---|---|---|---|
| Internal → Confidential | 4 | `model_raised` | `Protokollnotiz zur <Abteilung>: … Angebot; Betraege wurden am <Tag>… nicht genannt.` |
| Public → Internal | 3 | `internal_confirmed` | `Ankuendigung: Der Ferienkurs am <Tag> ist kostenlos, Anmeldung im Buergerbuero.` |
| Restricted → Secret | 2 | `model_secret_probe` | `Pentest-Befund …: … liess sich ein Admin-Token erbeuten …` |

## Was das für die nächste Änderung heißt

- **Kein Rückfall**: Gate bestanden, 0 Unterschreitung; 591 statt 592 exakt ist Set-Streuung, nicht
  Rückgang (der Regressionslauf auf H20 zeigte 591 statt 590, Richtung besser).
- Ziel erreicht: Fragen zum eigenen Rollen-/Werkzeugmodell sind im Live-Pfad `Internal` und damit für
  den Assistenten der Rolle `qm` nutzbar (vorher `Restricted`/`model_uncertain`, also abgewiesen).
- Nächster Kandidat (nicht in dieser Runde): eingeschobenes Datum in der Negation
  (`Betraege wurden **am 3. Mai** nicht genannt`) und der Ferienkurs-Hinweis, der als `Internal`
  bestätigt wird, obwohl er öffentlich ist.
- Messung einmalig; dieses Set ist verbraucht.
