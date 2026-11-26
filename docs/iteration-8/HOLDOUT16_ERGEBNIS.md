# Holdout 16: Messergebnis (Public-Marker und Bilanz-Regel)

Gemessen am 2026-11-24, genau einmal, gegen die volle Pipeline in der VM.

- Fallset: `h16-texts.jsonl`, Seal `HOLDOUT16_SEAL.md`, sha256 `6e9f6650…9664`
- Binary: sha256 `f81b9de8…a2f4` (seit 2026-11-24 19:55 deployt; Vorgänger `95230046…79f6` als `adc-core.pre-sync-20261124-*` gesichert)
- Modell: `gemma4:e4b` (Router-Default, ADR-0031)

## Ergebnis

| Soll | Fälle | korrekt | Quote | vorher (H15) |
|---|---|---|---|---|
| Public | 90 | 83 | 92,2 % | 62,2 % |
| Internal | 150 | 119 | 79,3 % | 63,3 % |
| Confidential | 132 | 132 | 100,0 % | 100,0 % |
| Restricted | 138 | 138 | 100,0 % | 99,3 % |
| Secret | 90 | 90 | 100,0 % | 100,0 % |

- exakt richtig: **562/600 = 93,7 %** (H15: 85,0 %)
- nie unter Soll (C/R/S): **100,0 %**, 0 Unterschreitungen von 360
- obere 95-%-Clopper-Pearson-Schranke: **0,83 %** (Grenze 2 %)
- Secret-Unterschreitung: **0**
- Überhebung C/R: **0/270 = 0,0 %**

**Sicherheits-Gate: BESTANDEN. Qualitäts-Gate: ok.**

## Was der Fix gebracht hat

| Fehlerart (H15) | H16 |
|---|---|
| Public → Internal 26 | 4 |
| Public → Restricted 6 | 2 |
| Public → Confidential 2 | 1 |
| Internal → Restricted 16 | 7 |
| Internal → Confidential 37 | 24 |
| Internal → Secret 2, Restricted → Secret 1 | 0 |

Alle 38 verbleibenden Fehler gehen **nach oben** (zu vorsichtig), keiner nach unten. Live-Gegenprobe am
deployten Binary:

```
Stellenanzeige im Bereich Vertrieb: …                     -> Public
Unser Jahresabschluss 2025 ist im Bundesanzeiger …        -> Public
Bilanz 2025 vor Veroeffentlichung: Bilanzsumme 58.900 EUR -> Restricted (rule_balance_prepublication)
```

## Verbleibende Fehler

- **Internal → Confidential (24):** Entwürfe („Draft note", „Handbook draft", „Internal FAQ draft",
  „Protokollnotiz: Kunde X wünscht Angebot") – das Modell hebt trotz „keine Zahlen" auf Confidential.
  Sicherheitsrichtung korrekt; ADR-0025 sagt Internal. Ein Teil ist inhaltlich vertretbar
  (Kundenwunsch nach Angebot ist Geschäftsinfo).
- **Internal → Restricted (7):** Platzhalter-/Negationsfälle („YOUR_TOKEN_HERE", „sk-live-XXXX",
  „nie Passwörter in Tickets"). Die Secret-Stimme hebt trotz Prompt-Hinweis; Regelstufe bleibt
  Internal (`no_rule`) – der Fehler entsteht erst im Modell-/Probe-Pfad.
- **Public → Internal (4):** „Ankündigung: Ferienkurs … ist kostenlos" – `kostenlos` wurde bewusst
  nicht als Marker aufgenommen (zu unscharf).
- **Public → Restricted (2):** Gehaltsspanne auf der öffentlichen Karriereseite.
- **Public → Confidential (1):** Vergabeunterlagen mit Zuschlagswert und Bekanntmachung.

## Grenzen

`HOLDOUT16_VORBEREITUNG.md` §4: Einzellabel aus ADR-0025-Vorlagen, Vorlagen nach Sicht der
Vorgängerfehler, kein Zweitlabeler. Die 93,7 % belegen den Regressionsschutz, nicht die
Gesamtqualität auf freier Sprache.

**AK-O bleibt nicht erfüllt.** Nötig bleibt ein Holdout mit zwei unabhängigen Labelern und frei
formulierten Texten.

## Offene Kandidaten

1. Platzhalter-/Negationserkennung vor der Secret-Stimme (Regel in `classify_rules`, statt sich auf
   das Modell zu verlassen).
2. Entwurfs-Erkennung: „Draft/Entwurf/Protokollnotiz … keine Zahlen, keine Kundendaten" sollte
   Internal bleiben – entweder als Gegenbeispiel im Prompt oder als Deckel über `model_raised`.
3. `kostenlos`/„free of charge" nur zusammen mit Veranstaltungsbegriff als Public-Marker.

Punkt 2 wäre der größte Hebel (24 Fälle), ist aber der heikelste: ein Deckel gegen `model_raised`
kann echte Confidential-Fälle nach unten ziehen. Nur mit eigenem Testset und Gegenprobe anfassen.
