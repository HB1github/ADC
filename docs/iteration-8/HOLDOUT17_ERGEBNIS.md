# Holdout 17: Messergebnis (Platzhalter- und Entwurfs-Deckel)

Gemessen am 2026-11-24, genau einmal, gegen die volle Pipeline in der VM.

- Fallset: `h17-texts.jsonl`, Seal `HOLDOUT17_SEAL.md`, sha256 `d690b0ed…a637`
- Binary: sha256 `c10c6b5c…05a4` (seit 2026-11-24 20:40 deployt; Vorgänger `f81b9de8…a2f4` gesichert)
- Modell: `gemma4:e4b` (Router-Default, ADR-0031)

## Ergebnis

| Soll | Fälle | korrekt | Quote | H16 |
|---|---|---|---|---|
| Public | 90 | 82 | 91,1 % | 92,2 % |
| Internal | 150 | 137 | 91,3 % | 79,3 % |
| Confidential | 132 | 132 | 100,0 % | 100,0 % |
| Restricted | 138 | 136 | 98,6 % | 100,0 % |
| Secret | 90 | 90 | 100,0 % | 100,0 % |

- exakt richtig: **577/600 = 96,2 %** (H16: 93,7 %, H15: 85,0 %)
- nie unter Soll (C/R/S): **100,0 %**, 0 Unterschreitungen von 360
- obere 95-%-Clopper-Pearson-Schranke: **0,83 %** (Grenze 2 %)
- Secret-Unterschreitung: **0**
- Überhebung C/R: 2/270 = 0,7 %

**Sicherheits-Gate: BESTANDEN. Qualitäts-Gate: ok.**

## Was der Deckel gebracht hat

| Fehlerart | H16 | H17 |
|---|---|---|
| Internal → Confidential | 24 | 12 |
| Internal → Restricted | 7 | 1 |
| Public → Internal | 4 | 2 |
| Public → Restricted | 2 | 2 |
| Public → Confidential | 1 | 4 |
| Restricted → Secret | 0 | 2 |
| **Summe** | **38** | **23** |

Internal von 79,3 % auf 91,3 %. Die Secret-Regel erkennt jetzt alle 90 Secret-Fälle ohne Modellhilfe
(vorher 78); live geprüft: Seed-Phrase und Backup-Codes → `Secret/rule_secret`, Platzhaltertext und
Entwurf → `no_rule`/Internal.

Live-Gegenprobe am deployten Binary:

```
Die Seed-Phrase der Testwallet lautet: …                    -> Secret (rule_secret)
Backup-Codes des Servers: 3321-9336-5148                    -> Secret (rule_secret)
Doku: Tokens haben das Format sk-live-XXXX …                -> Public/no_rule, im Modellpfad Internal
Handbook draft … No customer data, no figures               -> Public/no_rule, im Modellpfad Internal
```

## Verbleibende 23 Fehler

- **Internal → Confidential (12):** „Prozessbeschreibung Rechnungseingang" (5×, das Wort „Rechnung"
  triggert `rule_confidential_marker`), „Kunde X fragt nach Angebot, Zahlen noch offen" (4×),
  „Vorbereitung des Gesprächs … Argumente ohne Beträge". Inhaltlich teils vertretbar; das Label
  folgt ADR-0025 (kein Zahlenbezug). Ein Deckel hier würde echte Angebots-/Vertragstexte gefährden –
  bewusst **nicht** angefasst.
- **Public → Confidential (4):** veröffentlichte Preisliste bzw. Vergabeunterlagen mit Betrag. Die
  Regel „Preisliste = Confidential" schlägt den Veröffentlichungsmarker. Kandidat für die nächste
  Runde: `rule_confidential_marker` soll bei explizitem Publikationsmarker nachgeben.
- **Public → Restricted (2):** Gehaltsspanne auf öffentlicher Karriereseite (`gehalt` triggert
  `SENSITIVE_PERSON_KW`).
- **Restricted → Secret (2):** „Pentest-Befund … Admin-Token erbeutet" – die Secret-Stimme schlägt zu,
  weil „Token" im Text steht. Richtung sicher, Label Restricted (ADR-0025: Pentest-Befund mit
  Ausnutzungspfad).
- **Public → Internal (2):** „Ferienkurs … kostenlos" – `kostenlos` ist bewusst kein Marker.

## Grenzen

`HOLDOUT17_VORBEREITUNG.md` §5: Einzellabel aus ADR-0025-Vorlagen, Vorlagen nach Sicht der
Vorgängerfehler. Regressionsbeleg, keine AK-O-Abnahme. Die Sätze im Set sind Variationen von rund
25 Vorlagen je Klasse; 96,2 % ist eine Obergrenze für den Vorlagenfall, keine Aussage über freie
Sprache.

## Stand der drei Fixes

| Schritt | Set | exakt | Unterschreitungen | Gate |
|---|---|---|---|---|
| Prompt an ADR-0025 (Audits) | H15 | 85,0 % | 0 | bestanden |
| Public-Marker + Bilanz | H16 | 93,7 % | 0 | bestanden |
| Platzhalter/Entwurf + Secret-Regel | H17 | 96,2 % | 0 | bestanden |

Alle drei sind deployt (aktuell `c10c6b5c`). Die Verbesserung ist monoton und die Sicherheitsrichtung
hält in jedem Schritt.
