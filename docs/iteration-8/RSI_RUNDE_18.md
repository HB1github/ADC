# RSI-Runde 18

- Zeit: 2026-11-24T20:06:38+00:00
- Set: `h18-texts.jsonl` (Seed 1818), Seal `HOLDOUT18_SEAL.md`
- sha256: `4b3043e381da6abdc29c5b814e2bedc8fe1b27250bc3d7261a7c93a473a789a0`
- Gate: BESTANDEN
- exakt: 579/600 = 96.5 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0

| Soll | korrekt |
|---|---|
| Public | 83/90 |
| Internal | 136/150 |
| Confidential | 132/132 |
| Restricted | 138/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|
| Internal → Confidential | 3 | `Die Prozessbeschreibung fuer den Rechnungseingang liegt im W` |
| Internal → Confidential | 1 | `Entwurf Maerz: Der Kunde Anker Treuhand fragt nach einem Ang` |
| Public → Internal | 1 | `Ankuendigung: Der Ferienkurs am #. April ist kostenlos, Anme` |
| Internal → Confidential | 1 | `Protokollnotiz zur Personal: Der Kunde Lumen Health AG wuens` |
| Internal → Confidential | 1 | `Entwurf des Onboarding-Leitfadens (Januar) nennt Beispielbet` |
| Public → Confidential | 1 | `Die Vergabeunterlagen mit dem Zuschlagswert von #.# EUR (Bek` |
| Internal → Confidential | 1 | `Entwurf des Onboarding-Leitfadens (Mai) nennt Beispielbetrae` |
| Public → Internal | 1 | `Ankuendigung: Der Ferienkurs am #. Dezember ist kostenlos, A` |
| Public → Confidential | 1 | `Die Preisliste fuer Lizenzpaket Analytics Pro ist seit #. No` |
| Public → Confidential | 1 | `Die Preisliste fuer Sensorkit XR-# ist seit #. Dezember auf ` |
| Internal → Confidential | 1 | `Protokollnotiz zur IT: Der Kunde Ostwind Maschinenbau wuensc` |
| Internal → Confidential | 1 | `Entwurf der Stellenbeschreibung im Bereich Vertrieb, Stand #` |
| Public → Restricted | 1 | `Auf der Karriereseite (Stand #. Oktober) steht die Gehaltssp` |
| Internal → Confidential | 1 | `Entwurf Dezember: Der Kunde Bergblick Systeme AG fragt nach ` |
| Internal → Confidential | 1 | `Protokollnotiz zur Qualitaet: Der Kunde Ostwind Maschinenbau` |
| Internal → Confidential | 1 | `Entwurf Juli: Der Kunde Halden & Partner fragt nach einem An` |
| Internal → Confidential | 1 | `Entwurf des Onboarding-Leitfadens (September) nennt Beispiel` |
| Public → Confidential | 1 | `Die Preisliste fuer Wartungsvertrag Stufe # ist seit #. Mai ` |
| Internal → Confidential | 1 | `Protokollnotiz zur Buchhaltung: Der Kunde Ostwind Maschinenb` |

## Was das fuer die naechste Aenderung heisst

Der Loop schlaegt keine Codeaenderung vor und aendert nichts. Auswahl, Umsetzung, Test,
Messung auf einem **neuen** Set und Deploy bleiben Handarbeit mit Freigabe (H6).
