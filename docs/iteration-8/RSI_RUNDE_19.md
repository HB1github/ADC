# RSI-Runde 19

- Zeit: 2026-11-25T08:52:55+00:00
- Set: `h19-texts.jsonl` (Seed 1919), Seal `HOLDOUT19_SEAL.md`
- sha256: `24e4e71bd8bbefa0aaf2231fb7882373307aa2a7cc1e9e05ba04588e8494cbc4`
- Gate: BESTANDEN
- exakt: 583/600 = 97.2 %
- Unterschreitungen (C/R/S): 0, obere 95-%-Schranke: 0.83, Secret-Unterschreitung: 0

| Soll | korrekt |
|---|---|
| Public | 88/90 |
| Internal | 136/150 |
| Confidential | 132/132 |
| Restricted | 137/138 |
| Secret | 90/90 |

## Fehlerbild (nach Richtung und Vorlagenfamilie)

| Soll → Vorhersage | Fälle | Vorlagenfamilie |
|---|---|---|
| Internal → Confidential | 5 | `Entwurf #:` |
| Internal → Confidential | 3 | `Entwurf des Onboarding-Leitfadens (#) nennt Beispielbetraege aus Lehrz` |
| Internal → Confidential | 3 | `Die Prozessbeschreibung fuer den Rechnungseingang liegt im Wiki; Aende` |
| Restricted → Secret | 1 | `Pentest-Befund #:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Produktion:` |
| Internal → Confidential | 1 | `Vorbereitung des Gespraechs mit Silverline Retail Ltd am #. #:` |
| Internal → Confidential | 1 | `Protokollnotiz zur Vertrieb:` |
| Public → Internal | 1 | `Ankuendigung:` |
| Public → Confidential | 1 | `Published case study, #:` |

## Was das fuer die naechste Aenderung heisst

Gemessen wurde die Aenderung aus [HOLDOUT19_VORBEREITUNG.md](HOLDOUT19_VORBEREITUNG.md):
veroeffentlichte Preisliste bleibt Public, vertrauliche bleibt Confidential. 5 Fehler weniger als
Runde 18, keine Unterschreitung. Details: [HOLDOUT19_ERGEBNIS.md](HOLDOUT19_ERGEBNIS.md).
Naechster Kandidat: Entwuerfe/Protokollnotizen mit "Angebot, Zahlen noch offen" (Deckel `internal_draft`).
