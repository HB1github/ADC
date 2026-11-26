# Holdout 17: Messset für Platzhalter- und Entwurfs-Deckel

Stand 2026-11-24. Dritter Klassifizierer-Schritt; **kein unabhängiger Holdout** (§4).

## 1. Anlass

Holdout 16 (`HOLDOUT16_ERGEBNIS.md`) ließ 38 Fehler übrig, alle in die sichere Richtung:

- 24 Internal → Confidential: Entwürfe/Notizen ohne Zahlen („Handbook draft … No customer data, no figures",
  „Draft note … no figures confirmed yet", „Protokollnotiz … Beträge nicht genannt").
- 7 Internal → Restricted: Platzhalter und Anleitungen zu Zugangsdaten („YOUR_TOKEN_HERE",
  „sk-live-XXXX", „nie in eine Datei", „never into chat").
- Zusätzlich: 12 Secret-Fälle (Seed-Phrasen, Recovery-Codes, PINs) wurden **nur** vom Modell erkannt,
  nicht von den Regeln (ADR-0025 führt sie als Secret).

## 2. Änderungen

**Regeln (deterministisch, ohne Modell):**

- `credential_material()`: Seed-Phrasen (≥ 8 zusammenhängende Wörter ohne Füllwörter nach
  „Seed-Phrase"/„Passphrase"), Recovery-/Backup-Codes (Schlüsselwort + Wert mit ≥ 4 Ziffern) und
  PINs („PIN für/der/…" + Wert mit ≥ 4 Ziffern) sind jetzt Secret. Alle 90 Secret-Fälle der Sets
  H14–H16 werden damit von der Regelstufe erfasst (vorher 78).
- `mask_benign()` blendet ausdrückliche Negationen aus („no customer data", „keine Zahlen",
  „ohne Beträge", …), damit Schlagwort-Regeln nicht auf die Verneinung anspringen.
- `public_marker()`: ein Sperrhinweis („noch nicht veröffentlicht", „not yet published", „embargo")
  schlägt jeden Publikationsmarker.

**Deckel gegen Modell-Vermutungen (`internal_only`):**

- `credential_placeholder`: Platzhalter-/Anleitungsmarker, **keine** Vertrags-, Schutzrechts-,
  Personen- oder Gesundheitsbegriffe im Text.
- `internal_draft`: Entwurfs-/Notizmarker **und** ausdrückliche Negation von Zahlen/Kundendaten,
  ohne vertragliche, IP-, Personen- oder Gesundheitsbegriffe.
- Der Deckel greift nur, wenn die Regelstufe ≤ Internal ist (Ausnahme: `rule_business_secret`, das
  auch nur von einem Sperrhinweis stammen kann) und stuft nur **herunter**, was das Modell oder die
  Probe hochgezogen hat. Er kann nie unter die Regelklasse drücken und nie einen Regel-Treffer für
  Secret/Confidential/Restricted aufheben.

Tests: `seed_phrases_recovery_codes_and_pins_are_secret_by_rule`,
`placeholder_and_draft_without_figures_stay_internal` (inkl. Gegenprobe, dass ein echtes Passwort im
Entwurf weiterhin Secret ist), `published_balance_sheet_is_public_but_unpublished_is_restricted`.
VM: `cargo fmt`, `clippy -D warnings`, `cargo test -p adc-core --test classify` 30 passed / 1 ignored.

## 3. Präzisionsprobe vor der Messung

Der Deckel wurde über alle drei bisherigen Sets laufen gelassen (Nachbau der Bedingungen in Python):
H16 36 Treffer, H15 30 Treffer, **alle** auf Fälle mit Soll-Klasse Internal – kein einziger
Public-/Confidential-/Restricted-/Secret-Fall betroffen. Zusätzlich sind die Regel-Rückstufungen
gegenüber dem Vorzustand null (`classify-rules` auf H14/H15/H16 vor/nach verglichen).

## 4. Messung

```bash
tools/holdout14_gen.py --out h17-texts.jsonl --seed 1717 --max-pro-vorlage 8 \
  --exclude h14-texts.jsonl --exclude h15-texts.jsonl --exclude h16-texts.jsonl
tools/holdout-seal.sh h17-texts.jsonl --seal docs/iteration-8/HOLDOUT17_SEAL.md
tools/holdout_pipeline.py --cases h17-texts.jsonl --out <ergebnis>.json --db <db> --key <key> \
  --vm --binary <adc-core> --gate
```

Seal: `HOLDOUT17_SEAL.md`, `sha256 d690b0ed…a637`. Verteilung 90/150/132/138/90, 180 Grenzfälle,
300/300 de/en, keine Textüberlappung mit H14–H16.

## 5. Grenzen

Wie H15/H16: Einzellabel aus ADR-0025-Vorlagen, Vorlagen nach Sicht der Vorgängerfehler, kein
Zweitlabeler, keine freien Texte. Regressionsbeleg, keine AK-O-Abnahme.
