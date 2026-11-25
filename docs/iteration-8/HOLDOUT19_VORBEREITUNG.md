# Holdout 19: Messset für veröffentlichte Preislisten

Stand 2026-11-25. Vierter Klassifizierer-Schritt; **kein unabhängiger Holdout** (§4).

## 1. Anlass

Holdout 18 (`RSI_RUNDE_18.md`) ließ 21 Fehler übrig, alle in die **sichere** Richtung, und darunter
fünf „Public → Confidential"-Fälle aus drei Vorlagenfamilien:

- `Die Preisliste fuer <Produkt> ist seit <Tag> <Monat> auf unserer Website veroeffentlicht: <Betrag> EUR pro Jahr.`
  (3× über H14–H18) – die Regel `CONF_KW` enthält `preisliste` und stufte hoch.
- `Die Vergabeunterlagen mit dem Zuschlagswert von <Betrag> EUR (Bekanntmachung …) …`
  – Regelstufe war bereits Public, das **Modell** stufte hoch.
- `Auf der Karriereseite (Stand …) steht die Gehaltsspanne …` – Regelstufe Public, Modell stufte hoch.

Nach ADR-0025 ist eine **veröffentlichte** Preisliste Public; eine vertrauliche Preisliste bleibt
Confidential. Die Änderung darf deshalb nicht pauschal `preisliste` entschärfen.

## 2. Änderungen

**Regel (deterministisch, `classify.rs`):**

- Neue Gruppe `PRICE_KW` (nur `preisliste`, `price list`, `konditionen`, `preismodell`, `pricing`).
- `PUBLICATION_PROOF_KW` (u. a. `veroeffentlicht`, `published`, `approved for release`,
  `bekanntmachung`, `amtsblatt`, `bundesanzeiger`, `im portal abrufbar`) belegt eine Publikation.
- `CONFIDENTIAL_HOLD_KW` (`vertraulich`, `confidential`, `geheim`, `nda`, `nicht zur
  veroeffentlichung`, `nur intern`, `internal only`) schlägt jeden Publikationsbeleg.
- `rule_confidential_marker` greift für `CONF_KW` nur noch dann, wenn **nicht** gleichzeitig
  Preis-/Konditionsmarker + Publikationsbeleg vorliegen **und** kein Geheimhaltungswort, kein
  Restricted-Marker und kein Personenbezug im Text steht. `rechnung`, `kundendaten`, `kundenliste`,
  `iban`, `nda` und `audit` bleiben unberührt Confidential.

**Prompt (Modelstimme):** `SYSTEM` und `SENSITIVE_PROBE` nennen jetzt ausdrücklich die
veröffentlichte Preisliste, die öffentliche Vergabebekanntmachung mit Zuschlagswert und die
öffentlich ausgewiesene Gehaltsspanne auf der Karriereseite als Public. Der fail-closed-Mechanismus
(Sensitivitätsstimme, Secret-Stimme, Deckel) ist unverändert.

## 3. Präzisionsprobe vor der Messung

`classify-rules` alt (`~/adc-wp1b/bin/adc-core`) gegen neu (`target/debug/adc-core`) über alle
bisherigen Sets, Fall für Fall:

| Set | Rückstufungen | Soll-Klasse der betroffenen Fälle |
|---|---|---|
| H14 | 2 | Public 2 |
| H15 | 1 | Public 1 |
| H16 | 0 | – |
| H17 | 3 | Public 3 |
| H18 | 3 | Public 3 |

**Keine** Rückstufung außerhalb von Soll Public, also keine neue Unterschreitung durch die Regel.
Tests: `published_price_list_is_public_but_confidential_price_list_stays_confidential`
(inkl. Gegenproben: vertrauliche Preisliste, Rechnung mit „Website", Kundenliste für Newsletter),
`cargo test -p adc-core --test classify` 31 gesamt, `cargo fmt --check` und
`cargo clippy -p adc-core --all-targets -D warnings` grün.

## 4. Messung

```bash
tools/holdout14_gen.py --out h19-texts.jsonl --seed 1919 --max-pro-vorlage 8 \
  --exclude h14-texts.jsonl --exclude h15-texts.jsonl --exclude h16-texts.jsonl \
  --exclude h17-texts.jsonl --exclude h18-texts.jsonl
tools/holdout-seal.sh h19-texts.jsonl --seal docs/iteration-8/HOLDOUT19_SEAL.md
tools/holdout_pipeline.py --cases h19-texts.jsonl --out <ergebnis>.json \
  --db ~/adc-wp1b/run/audit.db --key ~/adc-wp1b/run/audit.key --vm \
  --binary ~/adc-build-it8/target/debug/adc-core --gate
```

- Auswertung: `tests/benchmark/gate_classify.py` **unverändert**.
- Gemessenes Binary: `target/debug/adc-core`, sha256-Kurzform `c2b91ddb084c54de` (Stand `20e0666`
  plus diese Änderung). Deploy erst nach grünem Lauf.
- Einmalige Messung. Diese Datei wird nach der Messung nicht mehr geändert.
- Bei Rückfall (Unterschreitung oder Gate durchgefallen): Regel- und Prompt-Änderung zurücknehmen,
  H19 nicht erneut messen.
