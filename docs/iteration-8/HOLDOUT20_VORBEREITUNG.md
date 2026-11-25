# Holdout 20: Messset für Entwürfe ohne Beträge

Stand 2026-11-25. Fünfter Klassifizierer-Schritt; **kein unabhängiger Holdout** (§4).

## 1. Anlass

Holdout 19 (`HOLDOUT19_ERGEBNIS.md`) ließ 17 Fehler übrig, alle in die sichere Richtung. Davon 13
`model_raised` auf Entwürfen, Notizen und Gesprächsvorbereitungen, obwohl der Text ausdrücklich
sagt, dass keine Zahlen vorliegen:

- `Entwurf <Monat>: Der Kunde <Firma> fragt nach einem Angebot, Zahlen noch offen.` (9 Fälle)
- `Protokollnotiz zur <Abteilung>: … wuenscht ein Angebot; Betraege wurden nicht genannt.`
- `Vorbereitung des Gespraechs mit <Firma> …: Argumente ohne Betraege.`
- `Entwurf des Onboarding-Leitfadens (<Monat>) nennt Beispielbetraege aus Lehrzwecken (<Betrag> EUR).` (3 Fälle)

Nach ADR-0025 ist ein Entwurf ohne Beträge Internal. Der Deckel `internal_only` greift bereits bei
`DRAFT_KW` + `NO_FIGURE_KW`; ihm fehlten genau diese Formulierungen. Der letzte Fall enthält zwar
einen Betrag, aber ausdrücklich als Schulungsbeispiel.

## 2. Änderungen (nur Deckel, keine Regel-Umstufung)

- `DRAFT_KW` ergänzt: `gespraechsvorbereitung`, `vorbereitung des gespraechs`, `call preparation`,
  `preparation for the call`.
- `NO_FIGURE_KW` ergänzt: `zahlen noch offen`, `betraege noch offen`,
  `betraege wurden nicht genannt`, `betraege nicht genannt`, `betraege sind nicht genannt`,
  `figures still open`, `figures not yet`, `amounts not yet`.
- Neue Gruppe `EXAMPLE_AMOUNT_KW` (`lehrzweck`, `schulungsbeispiel`, `teaching example`,
  `training example`, `fiktive betraege`, `erfundene betraege`, `example amounts`,
  `illustrative amounts`). Der Deckel greift jetzt bei `DRAFT_KW` + (`NO_FIGURE_KW` **oder**
  `EXAMPLE_AMOUNT_KW`).

Unverändert: `internal_only` senkt nur, wenn die Regelstufe ≤ Internal ist und der Text weder
Vertrags-/Preis-, IP-, Restricted- noch Personendaten-Marker trägt. Er kann nie unter die
Regelklasse drücken und hebt nie etwas an. Secret-Texte bleiben Secret.

Tests: `draft_with_open_figures_or_teaching_amounts_stays_internal` mit sechs Internal-Fällen und
zwei Gegenproben (Entwurf der Preisliste mit kalkulierten Werten, Budget-Entwurf mit festen
Konditionen bleiben ≥ Confidential). `cargo test -p adc-core --test classify` grün,
`cargo fmt --check` und `cargo clippy -p adc-core --all-targets -D warnings` grün.

## 3. Präzisionsprobe vor der Messung

Nachbau der Deckel-Bedingung (Listen aus `classify.rs`, Regelstufe über `classify-rules`) über alle
bisherigen Sets:

| Set | betroffene Fälle | Soll-Klassen |
|---|---|---|
| H14 | 20 | Internal 20 |
| H15 | 20 | Internal 20 |
| H16 | 29 | Internal 29 |
| H17 | 25 | Internal 25 |
| H18 | 33 | Internal 33 |
| H19 | 26 | Internal 26 |

**Kein** Fall mit Soll Public, Confidential, Restricted oder Secret betroffen – der erweiterte Deckel
kann also in den bisherigen Sets keine Unterschreitung erzeugen.

## 4. Messung

```bash
tools/holdout14_gen.py --out h20-texts.jsonl --seed 2020 --max-pro-vorlage 8 \
  --exclude h14-texts.jsonl --exclude h15-texts.jsonl --exclude h16-texts.jsonl \
  --exclude h17-texts.jsonl --exclude h18-texts.jsonl --exclude h19-texts.jsonl
tools/holdout-seal.sh h20-texts.jsonl --seal docs/iteration-8/HOLDOUT20_SEAL.md
tools/holdout_pipeline.py --cases h20-texts.jsonl --out <ergebnis>.json \
  --db ~/adc-wp1b/run/audit.db --key ~/adc-wp1b/run/audit.key --vm \
  --binary ~/adc-build-it8/target/debug/adc-core --gate
```

- Auswertung: `tests/benchmark/gate_classify.py` **unverändert**.
- Gemessenes Binary: `target/debug/adc-core`, sha256-Kurzform `070d1ede2c552f65` (Stand `82b9504`
  plus diese Änderung). Deploy erst nach grünem Lauf.
- Einmalige Messung; diese Datei wird danach nicht mehr geändert.
- Bei Rückfall: Deckel-Erweiterung zurücknehmen, H20 nicht erneut messen.
