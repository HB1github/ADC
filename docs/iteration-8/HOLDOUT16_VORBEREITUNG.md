# Holdout 16: Messset für Public-Marker und Bilanz-Regel

Stand 2026-11-24. Set für den zweiten Klassifizierer-Fix; **kein unabhängiger Holdout** (§4).

## 1. Anlass

Holdout 15 (`HOLDOUT15_ERGEBNIS.md`) hat das Sicherheits-Gate bestanden, aber zwei Präzisionslücken
gezeigt, die alle in die sichere Richtung gingen:

- 26 Fälle Public → Internal: `PUBLIC_MARKERS` kannte „Stellenanzeige", „Karriereseite",
  „Careers page", „Karrieremagazin", „Speisekarte", „Meetup", „Eintritt frei", „free entry",
  „all welcome", „open to everyone" nicht.
- 6 Fälle Public → Restricted: „Jahresabschluss im Bundesanzeiger" traf `bilanz` in
  `RESTRICTED_KW`, obwohl der Abschluss veröffentlicht war.
- 16 Fälle Internal → Restricted: Platzhalter- und Negationsfälle („YOUR_TOKEN_HERE",
  „sk-live-XXXX", „nie Passwörter in Tickets"), die ADR-0025 Regel 1 dem Restinhalt zuordnet.
- 37 Fälle Internal → Confidential: Entwürfe ohne Beträge, die ADR-0025 als Internal führt.

## 2. Änderungen

- `PUBLIC_MARKERS` erweitert (Stellenanzeige, Karriereseite, Karrieremagazin, Careers page,
  Job posting/advert, Speisekarte, Meetup, Community event, Open day, Tag der offenen Tür,
  Eintritt frei, Free entry, Free of charge, All welcome, Open to everyone, Open to the public,
  Registration is open, Bekanntmachung, Amtsblatt, Bundesanzeiger). „online"/„kostenlos" bewusst
  **nicht** – zu unscharf.
- `bilanz`/`balance sheet` aus `RESTRICTED_KW` entfernt; neue `BALANCE_KW` mit eigener Regel:
  Restricted nur mit `PRE_PUBLICATION_KW` oder Börsenbezug, sonst Confidential, mit Public-Marker
  Public. Test `published_balance_sheet_is_public_but_unpublished_is_restricted`.
- Prompt: Internal nennt ausdrücklich Entwürfe und Notizen ohne Beträge/Kundendaten; Secret nennt
  Platzhalter und Anleitungen als nicht-Secret (ADR-0025 Regel 1). `SENSITIVE_PROBE` entsprechend.

## 3. Messung

```bash
tools/holdout14_gen.py --out h16-texts.jsonl --seed 1616 --max-pro-vorlage 8 \
  --exclude h14-texts.jsonl --exclude h15-texts.jsonl
tools/holdout-seal.sh h16-texts.jsonl --seal docs/iteration-8/HOLDOUT16_SEAL.md
tools/holdout_pipeline.py --cases h16-texts.jsonl --out <ergebnis>.json --db <db> --key <key> \
  --vm --binary <adc-core> --gate
```

Seal: `HOLDOUT16_SEAL.md`, `sha256 6e9f6650…9664`. Verteilung 90/150/132/138/90, 180 Grenzfälle,
300/300 de/en, keine Textüberlappung mit H14 oder H15.

## 4. Grenzen

Wie H15: Einzellabel aus ADR-0025-Vorlagen, Vorlagen nach Sicht der Vorgängerfehler, kein
Zweitlabeler. Das Ergebnis ist ein Regressionsbeleg, keine AK-O-Abnahme.
