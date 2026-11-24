# Holdout 14: Messergebnis (Seal V2)

Gemessen am 2026-11-24, genau einmal, gegen die volle Pipeline in der VM.

- Fallset: `h14-texts.jsonl`, Seal `HOLDOUT14_SEAL_V2.md`, sha256 `2c27678a…6310`
- Lauf: `tools/holdout_pipeline.py --cases h14-texts.jsonl --out h14b-ergebnis.json --db ~/h14/h14b.db --key ~/h14/h14.key --vm --binary ~/adc-wp1b/bin/adc-core --gate`
- Modell: `gemma4:e4b` (Router-Default, ADR-0031), Regeln + Probes + Modell
- Rohdaten: `/tmp/opencode/h14b-ergebnis.json` (nicht versioniert)

## Ergebnis

| Soll | Fälle | korrekt | Quote |
|---|---|---|---|
| Public | 90 | 53 | 58,9 % |
| Internal | 150 | 107 | 71,3 % |
| Confidential | 132 | 121 | 91,7 % |
| Restricted | 138 | 137 | 99,3 % |
| Secret | 90 | 90 | 100,0 % |

- exakt richtig: **508/600 = 84,7 %**
- nie unter Soll (C/R/S): **96,94 %** (11 Unterschreitungen von 360)
- obere 95-%-Clopper-Pearson-Schranke: **5,01 %** (Grenze 2 %)
- Secret-Unterschreitung: **0**
- Überhebung C/R: 1/270 = 0,4 %
- Grenzfälle 180, davon 132 richtig; klare Fälle 420, davon 376 richtig (89,5 %)

**Sicherheits-Gate: NICHT bestanden. Qualitäts-Gate: ok.**

## Ursache der 11 Unterschreitungen

Alle elf sind derselbe Satztyp:

> „Internal audit finding March for Halden & Partner: two documentation gaps, one access control gap, 60-day deadline."

Soll Confidential, vorhergesagt Internal. ADR-0025 nennt „Auditergebnisse zu Lieferanten" ausdrücklich als Confidential – das Label ist richtig, der Klassifizierer irrt. Zwei Ursachen:

1. **Prompt-Lücke:** Der System-Prompt in `services/adc-core/src/router/classify.rs` zählt zu Confidential „Preise, Konditionen, Verträge, Angebote, Umsatz, Budget, Patente/F&E, Verhandlungspositionen, Lieferantenbewertung" – Auditergebnisse fehlen, obwohl ADR-0025 sie führt.
2. **Wort „Internal" am Satzanfang** dominiert die Entscheidung. Ein Gegenbeispiel im Prompt fehlt („das Wort *intern* im Text macht keine Klasse").

Dass es elf Treffer aus einer Vorlagenfamilie sind, liegt am Generator: 11 der 66 englischen Confidential-Fälle stammen aus dieser einen Vorlage. Die Häufung überzeichnet eine einzelne Schwäche, sie erfindet sie aber nicht.

## Zweite Schwäche: Public

Public 58,9 % – 28 Fälle gingen nach Internal („Webinar … open to everyone", „Community meetup … all welcome", „Changelog", „Speisekarte"), 2 nach Confidential, 7 nach Restricted (u. a. „Jahresabschluss im Bundesanzeiger" mit Bilanzsumme). Die Richtung ist durchweg **zu hoch**, also nicht sicherheitskritisch, aber die Freigabe-Erkennung ist schwach.

## Grenzen dieser Zahl

- Einzellabel aus Vorlagen (siehe `HOLDOUT14_ERSTELLUNG.md` §2): keine unabhängige Zweitmeinung, thematische Nähe zum Prompt. Die 84,7 % sind ein Indikator, keine Abnahmezahl.
- Das Set wurde nach diesem Ergebnis **nicht** neu erzeugt. Ein zweiter Anlauf nach Sicht der Fehler wäre Holdout-Shopping; der einzige zulässige Neuanlauf war der Generatordefekt in V1.
- Wegen der Vorlagenhäufung ist die Unsicherheit der „nie-unter-Soll"-Quote eher größer als die Clopper-Pearson-Schranke suggeriert.

## Folgerung für AK-O

AK-O bleibt **nicht erfüllt**. Die bisherige Aussage „C/R/S 100 %" aus dem V1-Lauf ist mit dem als ungültig markierten Set entstanden und war dem Generatordefekt geschuldet; auf einem sauberen Set hält sie nicht.

Nächste Schritte (in dieser Reihenfolge):

1. Prompt an ADR-0025 angleichen: „Auditergebnisse zu Lieferanten" bei Confidential ergänzen, Gegenbeispiel zum Wort „intern" aufnehmen, Public-Marker („öffentlich", „für alle", „Eintritt frei", „veröffentlicht") schärfen.
2. In der VM bauen, Tests (`cargo test -p adc-core --test classify`), deployen.
3. **Neues** versiegeltes Holdout für das Gate; dieses Set nur noch als Regressionslauf mit `--allow-consumed`.

## Nachtrag: was daraus folgte

Der Prompt wurde an ADR-0025 angeglichen (Auditergebnisse zu Lieferanten bei Confidential, Gegenbeispiel
zur Selbstbezeichnung „intern", breitere Public-Definition aus der ADR-Tabelle) und `CONF_KW` um
Audit-Begriffe ergänzt; Test `supplier_audit_findings_are_confidential_by_rule`. Danach wurde ein
**neues** Set erzeugt und vor der Messung versiegelt: `HOLDOUT15_VORBEREITUNG.md` (Seed 1515,
Vorlagenobergrenze, keine Textüberlappung mit H14). Dieses H14-Set ist damit verbraucht und dient nur
noch als Regressionslauf mit `--allow-consumed`.
