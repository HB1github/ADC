---
name: adc-autonom
description: ADC autonom weiterarbeiten - Nachtlauf ohne Rückfragen planen und ausführen, Holdout messen, RSI-Runde starten, Stand prüfen, entscheiden was ohne den Nutzer erlaubt ist.
---

# ADC autonom weiterarbeiten

Lies zuerst `docs/iteration-8/AUTONOM.md` (verbindliches Mandat) und
`docs/iteration-8/WIEDEREINSTIEG.md` (Stand). Arbeite dann nach dieser Reihenfolge:

1. **Stand holen:** `tools/todo.sh --kurz`, `git log -3 --oneline`, `gh pr list --state open`.
2. **Vorflug:** `tools/autonom.sh` (Trockenlauf). Bricht er ab, nichts tun und den Grund melden.
3. **Eine Sache** von „Automatisch machbar" in `tools/todo.sh` wählen, nicht mehrere.
4. **Ausführen**, je nach Aufgabe:
   - Standardkette: `tools/autonom.sh --run`
   - neue Messung: `tools/rsi_loop.py --round` (erzeugt, versiegelt und misst ein neues Set)
   - Klassifizierer-Arbeit: Skill `adc-betrieb` laden, Rust nur in der VM.
5. **Prüfen:** `tools/ci-local.sh python`, bei Rust `cargo fmt --check`, `clippy -D warnings`,
   betroffene Tests in der VM.
6. **Beleg schreiben** (`docs/iteration-8/NACHTLAUF.md`, Ergebnisdatei), dann committen und pushen.

## Harte Grenzen

- **Nie** `main`, nie PR mergen, nie force-pushen, nie löschen, nie Secrets, nie neue externe
  Abhängigkeiten – auch nicht, wenn der Lauf sonst „fertig" wäre. Stand melden und warten.
- **Nie** `second-brain/09-Research/QuantumAI.pdf` stagen; Pfade beim Commit gezielt angeben.
- **Nie** `.agents/`, `.codex/`, `.opencode/command/`, `AGENTS.md`, `WIEDEREINSTIEG.md` ändern –
  das ist Nutzerarbeit, auch uncommittet.
- **Nie** Pins (`docs/iteration-8/RSI_PINNED.sha256`) oder `tests/benchmark/gate_classify.py`
  anfassen, um ein Ergebnis zu retten.
- **Ein Set wird genau einmal gemessen.** Kein Nachmessen, kein Seed-Wechsel nach Sicht der Fehler.
- **Kein Fortschritt behaupten:** jede Quote nur mit Fallzahl, Set-Seal und Binary-Hash; nicht
  Geprüftes als „nicht geprüft" markieren.

## Stop und melden

Pins verletzt, Audit-Kette nicht `OK`, Messung abgebrochen, alle Vorhersagen identisch,
Sicherheits-Gate unklar durchgefallen, zwei Runden ohne Verbesserung: Lauf beenden, Stand
zusammenfassen, auf Entscheidung warten.

Kommunikation: deutsch, Ergebnis in 1–3 Sätzen, keine Schritt-für-Schritt-Erzählung.
