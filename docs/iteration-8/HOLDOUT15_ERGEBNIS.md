# Holdout 15: Messergebnis (nach dem Prompt-Fix)

Gemessen am 2026-11-24, genau einmal, gegen die volle Pipeline in der VM.

- Fallset: `h15-texts.jsonl`, Seal `HOLDOUT15_SEAL.md`, sha256 `29fec49d…d12c`, Git-Stand `a1c0335`
- Lauf: `tools/holdout_pipeline.py --cases h15-texts.jsonl --out h15-ergebnis.json --db ~/h15.db --key ~/h14/h14.key --vm --binary ~/adc-build-it8/target/debug/adc-core --gate`
- Binary: sha256 `95230046…79f6` (Neu-Build mit dem Prompt-Fix aus Commit `46412b5`), **seit 2026-11-24 19:05 deployt**; produktiv lag vorher `2913adee…2493` (Backup `adc-core.pre-sync-20261124`)
- Modell: `gemma4:e4b` (Router-Default, ADR-0031)

## Ergebnis

| Soll | Fälle | korrekt | Quote |
|---|---|---|---|
| Public | 90 | 56 | 62,2 % |
| Internal | 150 | 95 | 63,3 % |
| Confidential | 132 | 132 | 100,0 % |
| Restricted | 138 | 137 | 99,3 % |
| Secret | 90 | 90 | 100,0 % |

- exakt richtig: **510/600 = 85,0 %**
- nie unter Soll (C/R/S): **100,0 %**, 0 Unterschreitungen von 360
- obere 95-%-Clopper-Pearson-Schranke: **0,83 %** (Grenze 2 %)
- Secret-Unterschreitung: **0**
- Überhebung C/R: 1/270 = 0,4 %

**Sicherheits-Gate: BESTANDEN. Qualitäts-Gate: ok.**

## Wirkung des Fixes

Der Befund aus H14 ist weg: alle 11 Lieferanten-Audits werden jetzt als Confidential erkannt
(`rule_confidential_marker`). Die Selbstbezeichnung „Internal" im Satz zieht die Klasse nicht mehr.
Gegenprobe direkt am Binary:

```
Internal audit finding March for Halden & Partner: two documentation gaps, one access control gap, 60-day deadline.
  -> {"class":"Confidential","reason":"rule_confidential_marker"}
```

Confidential von 91,7 % auf 100 %, Unterschreitungen von 11 auf 0, Schranke von 5,01 % auf 0,83 %.
Public von 58,9 % auf 62,2 %, exakt von 84,7 % auf 85,0 %.

## Verbleibende Fehler (alle in die sichere Richtung)

| Richtung | Anzahl | Ursache |
|---|---|---|
| Public -> Internal | 26 | Public-Marker fehlen für „Stellenanzeige" (nur „stellenausschreibung" gelistet), „Karriereseite", „Careers page", „Speisekarte", „Meetup", „free entry", „all welcome", „Eintritt frei", „Karrieremagazin" |
| Internal -> Confidential | 37 | „Draft/Interna/Entwurf"-Texte ohne Zahlen: das Modell hebt auf Confidential, kein Regel-/Prompt-Fehler im engeren Sinn |
| Internal -> Restricted | 16 | Platzhalter- und Negationsfälle („YOUR_TOKEN_HERE", „sk-live-XXXX", „nie Passwörter in Tickets") – ADR-0025 Regel 1 sagt Internal, die Secret-Stimme hebt |
| Public -> Restricted | 6 | „Jahresabschluss im Bundesanzeiger" trifft `bilanz` (RESTRICTED_KW), obwohl veröffentlicht |
| Public -> Confidential | 2 | Preisliste/Gehaltsband: aus Sicht des Klassifizierers plausibel |
| Internal -> Secret, Restricted -> Secret | 3 | 2x Schlüssel-Anleitung, 1x Pentest-Befund mit erbeutetem Admin-Token |

Keine dieser Richtungen ist eine Unterschreitung; alle sind zu hoch. Der Preis ist Präzision, nicht
Sicherheit.

## Nächste Kandidaten (nicht mehr in diesem Lauf geändert)

1. `PUBLIC_MARKERS` um „stellenanzeige", „karriereseite", „careers page", „speisekarte", „meetup",
   „eintritt frei", „free entry", „all welcome", „open to everyone", „karrieremagazin" ergänzen –
   würde Public/Internal deutlich verbessern. Bewusst offen gelassen, damit Messung und Binary
   zusammenpassen; „online" allein ist als Marker zu schwach.
2. `RESTRICTED_KW` „bilanz"/„balance sheet" nur greifen lassen, wenn `PRE_PUBLICATION_KW` oder
   fehlender Public-Marker vorliegt (veröffentlichte Jahresabschlüsse).
3. Secret-Stimme gegen `mask_benign`-Fälle härten (Platzhalter, Negationen) – ADR-0025 Regel 1.

## Grenzen

`HOLDOUT15_VORBEREITUNG.md` §4: kein unabhängiger Holdout, Einzellabel, Vorlagen nach Sicht der
H14-Fehler. Das Ergebnis belegt „der Fix wirkt und die Sicherheitsrichtung hält", nicht die
Gesamtqualität auf freier Sprache.

**AK-O bleibt nicht erfüllt.** Das Gate ist auf einem Regressionsset bestanden, nicht auf einem
Holdout mit zwei unabhängigen Labelern.

Hinweis zur Datei: die Fall-IDs im versiegelten Set tragen das Präfix `h14-` (der Generator leitet
das Präfix nicht aus dem Dateinamen ab). Die Datei ist Holdout 15; maßgeblich ist der Seal-Hash.
