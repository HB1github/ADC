# Holdout 22: Messset für Fragen zum eigenen Rollen- und Werkzeugmodell

Stand 2026-11-25. Siebter Klassifizierer-Schritt; **kein unabhängiger Holdout** (§4).

## 1. Anlass

Live-Gegenprobe am Assistenten (Chat, Rolle `qm`, Grenze `Internal`):

| Frage | vorher | Soll |
|---|---|---|
| `Was steht im Rollenmodell?` | Internal | Internal |
| `Was steht im Rollenmodell zur Rolle qm?` | **Restricted** (`model_uncertain`) | Internal |
| `Welche Werkzeuge hat die Rolle qm?` | **Restricted** (`model_uncertain`) | Internal |
| `Welche Rollen gibt es im Broker?` | **Restricted** (`model_uncertain`) | Internal |

Die Klassenzuordnung der Frage entscheidet, ob der Assistent überhaupt suchen darf. Fragen zum
Aufbau des Systems selbst (Rollen, Werkzeuge, Prozesse) sind kein Geschäftsgeheimnis; sie stehen in
`AGENTS/tools.json` und `run/broker/roles.json`. Das Klassenmodell antwortete darauf `Unknown`, und
`Unknown` wird fail-closed zu `Restricted` (`rule.class.max(Restricted)`). Ergebnis: eine
Rollenfrage an den eigenen Assistenten wird abgewiesen.

Determinismus geprüft: dieselbe Frage dreimal gestellt liefert dreimal dieselbe Klasse
(`Rollenmodell` ohne Rollenbezug Internal, mit `Rolle qm` Restricted), es ist also keine Zufallsstreuung.

## 2. Änderung (nur Prompt, keine Regel, keine Schwelle)

- `SYSTEM`: bei **Internal** steht jetzt zusätzlich „sowie Fragen zum Aufbau des Systems selbst
  (welche Rollen, Werkzeuge oder Prozesse es gibt), solange weder Zugangsdaten noch Daten
  identifizierbarer Personen genannt sind".
- `SYSTEM`: der Unsicherheitssatz ist präzisiert – `Unknown` gilt für echte Mischinhalte, nicht für
  unbekannte Formulierungen oder Fragen zum Systemaufbau.

Unverändert: `classify_rules`, `internal_only`, Sensitivitäts- und Secret-Stimme, der fail-closed-Pfad
`Unknown → Restricted` für alles andere. Die Änderung kann eine Klasse nur dann senken, wenn das Modell
vorher `Unknown` lieferte; Regeltreffer bleiben als Untergrenze (`rule.class.max(...)`).

## 3. Regressionslauf (verbrauchtes Set, bewusst, keine Gate-Wertung)

`h20-texts.jsonl` (bereits verbraucht) mit neuem Binary gegen den gespeicherten Lauf:

| Kennzahl | alt (`070d1ede…`) | neu (`4fbb56cc…`) |
|---|---|---|
| exakt | 590/600 | **591/600** |
| Unterschreitung C/R/S | 0 | **0** |
| geänderte Fälle | – | 1, Richtung besser (Prozessbeschreibung Rechnungseingang → Internal) |

Kein Fall wurde schlechter, keiner rutschte unter Soll. Tests: `cargo test -p adc-core --test classify`
32 grün, `cargo fmt --check` und `cargo clippy -p adc-core --all-targets -D warnings` grün.

Live-Gegenprobe mit dem neuen Binary: alle vier Rollenfragen → `Internal`/`internal_confirmed`;
`Passwort ... Tr0ub4dor&3x` → `Secret`/`rule_secret`; `Kundenliste ...` und `Rechnung 4711 ...` →
`Restricted`/`model_raised` (unverändert gegenüber dem ausgelieferten Binary).

## 4. Messung

```bash
tools/holdout14_gen.py --out h22-texts.jsonl --seed 2222 --max-pro-vorlage 8 \
  --exclude h14-texts.jsonl --exclude h15-texts.jsonl --exclude h16-texts.jsonl \
  --exclude h17-texts.jsonl --exclude h18-texts.jsonl --exclude h19-texts.jsonl \
  --exclude h20-texts.jsonl --exclude h21-texts.jsonl
tools/holdout-seal.sh h22-texts.jsonl --seal docs/iteration-8/HOLDOUT22_SEAL.md
tools/holdout_pipeline.py --cases h22-texts.jsonl --out <ergebnis>.json \
  --db ~/adc-wp1b/run/audit.db --key ~/adc-wp1b/run/audit.key --vm \
  --binary ~/adc-build-it8/target/debug/adc-core --gate
```

- Auswertung: `tests/benchmark/gate_classify.py` **unverändert**.
- Gemessenes Binary: sha256-Kurzform `4fbb56ccc8fd0fc9` (Stand `2496c12` plus diese Änderung).
- Einmalige Messung; diese Datei wird danach nicht mehr geändert.
- Bei Rückfall (Unterschreitung oder Gate durchgefallen): Prompt-Änderung zurücknehmen, H22 nicht
  erneut messen.
