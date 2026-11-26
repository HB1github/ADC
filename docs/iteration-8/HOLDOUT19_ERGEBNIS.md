# Holdout 19: Messergebnis (veröffentlichte Preislisten)

Set: `h19-texts.jsonl`, Seal [`HOLDOUT19_SEAL.md`](HOLDOUT19_SEAL.md), sha256
`24e4e71b…4cbc4`, Seed 1919, 600 Fälle, ohne Textüberlappung zu H14–H18.
Gemessen **einmal** am 2026-11-25 mit `~/adc-build-it8/target/debug/adc-core`
(sha256-Kurzform `c2b91ddb084c54de`, Stand `0bc8ce0`), Router-Default `gemma4:e4b`.
Auswertung `tests/benchmark/gate_classify.py` unverändert.

## Ergebnis

| Kennzahl | Wert |
|---|---|
| exakt | **583/600 = 97,2 %** (H18: 96,5 %) |
| Unterschreitungen Confidential/Restricted/Secret | **0** von 360 |
| nie unter Soll (C/R/S) | 100 % |
| obere 95-%-Clopper-Pearson-Schranke | 0,83 % |
| Secret-Unterschreitung | 0 |
| Überhebung Confidential/Restricted | 1/270 = 0,4 % |
| Sicherheits-Gate | **BESTANDEN** |
| Qualitäts-Gate | ok |

| Soll | korrekt |
|---|---|
| Public | 88/90 |
| Internal | 136/150 |
| Confidential | 132/132 |
| Restricted | 137/138 |
| Secret | 90/90 |

## Fehlerbild (17 Fälle, alle in die sichere Richtung)

| Soll → Vorhersage | Fälle | Ursache | Vorlagenfamilie |
|---|---|---|---|
| Internal → Confidential | 9 | `model_raised` | `Entwurf <Monat>: Der Kunde <Firma> fragt nach einem Angebot, Zahlen noch offen.` |
| Internal → Confidential | 3 | `model_raised` | `Entwurf des Onboarding-Leitfadens (<Monat>) nennt Beispielbetraege aus Lehrzwecken (<Betrag> EUR).` |
| Internal → Confidential | 1 | `model_raised` | `Protokollnotiz zur <Abteilung>: Der Kunde <Firma> wuenscht ein Angebot; Betraege ...` |
| Internal → Confidential | 1 | `model_raised` | `Vorbereitung des Gespraechs mit <Firma> ...: Argumente ohne Betraege.` |
| Internal → Confidential | 3 | `rule_confidential_marker` | `Die Prozessbeschreibung fuer den Rechnungseingang liegt im Wiki ...` |
| Restricted → Secret | 1 | `model_secret_probe` | `Pentest-Befund ...: Ueber eine ungepatchte Schnittstelle liess sich ein Admin-Token erbeuten ...` |
| Public → Confidential | 1 | `model_raised` | `Published case study, <Monat>: <Firma> cut processing time by 30 percent, saving <Betrag> EUR` |
| Public → Internal | 1 | `internal_confirmed` | `Ankuendigung: Der Ferienkurs am <Tag>. <Monat> ist kostenlos, Anmeldung im Buergerbuero.` |

Die drei Zielvorlagen aus [`HOLDOUT19_VORBEREITUNG.md`](HOLDOUT19_VORBEREITUNG.md) §1 sind
verschwunden: keine einzige „Public → Confidential"-Verwechslung einer **veröffentlichten**
Preisliste, Vergabebekanntmachung oder Karriereseiten-Gehaltsspanne mehr. Übrig bleiben zwei
andere Vorlagen (Case Study, Ferienkurs) und die Modellstimme bei Entwürfen.

## Was das für die nächste Änderung heißt

- **Kein Rückfall**: Gate bestanden, keine Unterschreitung, 5 Fehler weniger als H18.
- Nächster Kandidat (nicht in dieser Runde): `Entwurf … Angebot, Zahlen noch offen` und
  `Protokollnotiz … wuenscht ein Angebot` bleiben Internal, obwohl kein Betrag genannt ist –
  der Deckel `internal_draft` erkennt diese Negation noch nicht. Erwartung: bis zu 11 Fälle,
  alle aus Soll Internal, also wieder nur Rückstufungen oberhalb der Regelstufe.
- `Prozessbeschreibung fuer den Rechnungseingang` ist ein Prozess-Text; `rechnung` in `CONF_KW`
  greift auf das Wort, nicht auf einen Betrag. Separat zu prüfen, nicht zusammen mit Preisen.
- Messung einmalig; dieses Set ist verbraucht.
