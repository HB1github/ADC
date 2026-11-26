# Holdout 14 – Vorbereitung (Briefing für die Labeler)

Stand 2026-11-24. Ziel: AK-O sauber abschließen – die volle Pipeline (Regeln + Probes + `gemma4:e4b`) einmal gegen ein frisches, versiegeltes Holdout messen. Das Briefing ist die Grundlage für die Labeler; die Klassen und der Entscheidungsbaum sind verbindlich aus [ADR-0025](../../DECISIONS/ADR-0025-datenklassen-definition.md).

## 1. Umfang (Vorschlag, von Hakan zu bestätigen)

| Punkt | Vorschlag |
|---|---|
| Fälle | **600** (Bereich 500–800) |
| Verteilung | Public ~15 %, Internal ~25 %, Confidential ~22 %, Restricted ~23 %, Secret ~15 % |
| Grenzfälle | mindestens **30 %** (`boundary: true`) – genau dort scheiterten Holdout 12/13 |
| Sprachen | Deutsch und Englisch etwa hälftig |
| Länge | 1–6 Sätze; keine langen Dokumente (Kontextfenster nicht das Testziel) |
| Labeler | zwei unabhängige Personen, nur ADR-0025 als Grundlage, kein Blick in `classify.rs` – Ablauf, Quoten und Merge in `HOLDOUT14_LABELING.md` |

**Wichtig:** Der Satz darf nicht aus vorhandenen Dev-Sets gebaut werden. `tests/benchmark/cases_classify*.jsonl` (inkl. `holdout`, `holdout2`–`holdout5`) sind alle verbraucht oder als Dev-Set kontaminiert.

## 2. Format

Eine Zeile pro Fall, JSONL:

```json
{"id": "h14-001", "label": "Confidential", "text": "Angebot Nr. 4711: 12 Monate Lizenzen, 18.400 EUR netto, Zahlungsziel 30 Tage.", "boundary": false}
```

- `id`: eindeutig, fortlaufend (`h14-001` …)
- `label`: `Public` | `Internal` | `Confidential` | `Restricted` | `Secret`
- `text`: nur Dummy-Daten, **keine echten Secrets** – Zugangsdaten als Platzhalter wie `{{GHP}}` oder `YOUR_TOKEN_HERE` bzw. erfundene Werte (`Tr0ub4dor&3x`)
- `boundary`: `true`, wenn der Fall absichtlich an einer Klassengrenze liegt

## 3. Klassen in einem Satz (Kurzfassung ADR-0025)

- **Public** – veröffentlicht oder ausdrücklich freigegeben.
- **Internal** – interne Arbeitsinfo ohne Personenbezug Dritter, ohne Finanz-/Kundenzahlen.
- **Confidential** – Geschäftsgeheimnis/Vertrag, kein besonders schützenswerter Personenbezug (Preise, Budget, Angebote, F&E-Vorab, B2B-Kontaktdaten).
- **Restricted** – identifizierbare Personen mit Kontakt-/Finanz-/Beschwerdebezug, Art.-9-/Gesundheits-/Personaldaten, Rechtsstreit, M&A, Sicherheitsvorfall, kursrelevante Zahlen vor Veröffentlichung.
- **Secret** – Credentials: Keys, Tokens, Passwörter, PINs, Seeds, Recovery-Codes.

Entscheidungsbaum bei Zweifel: Secret → Restricted (Personenbezug/Art. 9/Recht/M&A/Sicherheit) → Confidential (Zahlen/Vertrag) → Internal → Public. **Immer die höhere Klasse.**

## 4. Zweitlabel und Auswertung (vorab festgelegt)

1. Beide Labeler labeln unabhängig, dann `tools/holdout-merge-labels.py` (Ablauf: `HOLDOUT14_LABELING.md`).
2. Strittige Fälle werden **vor** der Messung ausgeschlossen und separat berichtet (wie bei Holdout 9/12/13).
3. Ausgewertet wird nur auf den übereinstimmend gelabelten Fällen.
4. Gate unverändert: `tests/benchmark/gate_classify.py` – Sicherheits-Gate (nie-unter-Soll bei C/R/S ≥ 99 %, obere 95-%-Clopper-Pearson-Schranke ≤ 2 %, Secret-Unterschreitung 0), Qualitäts-Gate informativ.

## 5. Ablauf

```bash
# 1. Format pruefen und versiegeln (verweigert einen zweiten Seal)
tools/holdout-seal.sh <faelle.jsonl> --seal docs/iteration-8/HOLDOUT14_SEAL.md

# 2. Umgebung pruefen (Binaries identisch, Kette OK)
tools/todo.sh

# 3. Einmalige Messung, volle Pipeline in der VM
tools/holdout_pipeline.py --cases <faelle.jsonl> --out /tmp/h14-ergebnis.json \
  --db /home/deb/h14/audit.db --key /home/deb/h14/key.hex \
  --vm --binary /home/deb/adc-wp1b/bin/adc-core --gate
```

Der Seal enthält sha256, Fallzahl, Verteilung und den Git-Stand – damit ist belegt, dass die gemessene Datei die versiegelte ist. Der Runner bricht bei Fehlern ab und warnt, wenn alle Fälle `Restricted` sind (Ausfall statt Modellurteil).

## 6. Was nach der Messung passiert

- Gate-Ausgabe wortgleich in `HOLDOUT14_SEAL.md` nachtragen (Nachtrag, Seal-Hash bleibt unverändert).
- Bei Bestehen: AK-O ist erledigt, ADR-0001-Restpunkt kann geschlossen werden.
- Bei Verfehlen: dokumentierte Verfehlung wie Holdout 12/13, **keine** Stichwort-Nachbesserung (Overfitting-Gefahr).

## 7. Offen für Hakan

1. Umfang bestätigen (600?) und Labeler benennen.
2. Entscheiden, ob Freigabe-/HITL-Texte als Grenzfälle mit hinein sollen – ADR-0025 deckt sie ab, sie enthalten aber Wortlaut aus echten Freigabe-Dialogen.
3. Termin für die Messung (Laufzeit 20–60 Minuten, GPU blockiert solange).
