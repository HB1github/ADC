# Autonomie-Mandat für den Nachtlauf

Stand 2026-11-24. Verbindlich für jeden Lauf, in dem ich ohne Rückfrage arbeite.
Kurzfassung: **Messen, schreiben, testen, committen und pushen auf dem Nachtlauf-Branch darf ich
allein. Alles, was nach außen wirkt oder unwiderruflich ist, braucht dein Wort.**

## 1. Stufen

| Stufe | Erlaubt ohne Rückfrage | Beispiele |
|---|---|---|
| **S0 – frei** | Lesen, messen, generieren, versiegeln, testen, dokumentieren, committen, auf den Nachtlauf-Branch pushen | Holdout erzeugen und einmal messen, Fehlerbild verdichten, Prompt/Regeln ändern, `ci-local.sh`, `NACHTLAUF.md` fortschreiben |
| **S1 – frei, aber mit Backup + Beleg** | Deploy auf die VM, Broker neu starten, Audit-Kette prüfen | `adc-core` nach grünem Lauf ersetzen (vorher `pre-sync`-Backup), Live-Gegenprobe, `verify` |
| **S2 – nur auf dein Wort** | `main` anfassen, PR mergen, force-push, Branch/Dateien löschen, Secrets, Kosten, neue externe Abhängigkeiten | Merge von PR #33, `git push --force`, `rm` von Nutzerdateien |

S2 bleibt gesperrt, auch wenn ein Lauf sonst „fertig" wäre. Ich melde dann den Stand und warte.

## 2. Ablauf eines autonomen Laufs

1. **Einstieg lesen:** `docs/iteration-8/WIEDEREINSTIEG.md`, `git status --short --branch`,
   `git log -3 --oneline`, `gh pr list --state open`, `tools/todo.sh --kurz`.
2. **Vorflug prüfen** (`tools/autonom.sh` ohne `--run`): Branch ≠ `main`, keine fremden
   uncommitteten Dateien im Weg, Pins unverändert, VM erreichbar, Audit-Kette `OK`.
3. **Eine Sache pro Lauf.** Nicht drei Baustellen mischen. Die Auswahl steht unter
   „Automatisch machbar" in `tools/todo.sh`.
4. **Erst messen, dann ändern, dann neu messen** – auf einem **neuen, vorher versiegelten** Set.
   Ein Set wird genau einmal gemessen.
5. **Prüfen statt behaupten:** `tools/ci-local.sh python`, bei Rust-Arbeit in der VM
   `cargo fmt --check`, `clippy -D warnings`, betroffene Tests. Unbekanntes als „nicht geprüft"
   markieren.
6. **Beleg schreiben**, bevor committet wird: Ergebnis, Grenzen, offene Punkte.
7. **Committen und pushen** (nur eigene Pfade, nie `second-brain/09-Research/QuantumAI.pdf`,
   nie Holdout-Inhalte) und `docs/iteration-8/NACHTLAUF.md` fortschreiben.

## 3. Stop-Bedingungen (Lauf sofort beenden, Stand melden)

- Pins verändert (`tools/rsi_loop.py --check` → Exit 3): Prüfmaßstab wurde angefasst.
- Audit-Kette nicht `OK`.
- Ein Messlauf bricht ab oder liefert für alle Fälle dieselbe Klasse.
- Sicherheits-Gate fällt durch und die Ursache ist unklar.
- Zwei Runden ohne Verbesserung (`tools/rsi_loop.py --round` endet mit Exit 4).
- Eine Änderung würde eine Confidential-Regel schwächen und lässt sich nicht durch einen
  unabhängigen Test absichern.
- Etwas fällt unter S2.

## 4. Was ich nicht tue, auch nicht autonom

- **Kein eigenes Labeln und kein Umschreiben des Prüfmaßstabs.** AK-O bleibt offen, bis zwei
  unabhängige Labeler ein freies Set gelabelt haben. Der Loop optimiert auf Vorlagen und darf das
  nicht als Gesamtqualität ausgeben.
- **Kein „grün reden".** Quote ohne Sicherheitsrichtung zählt nicht; jede Zahl bekommt Fallzahl,
  Set-Seal und Binary-Hash.
- **Keine Aufräumaktion** an `.agents/`, `.codex/`, `.opencode/`, `AGENTS.md` oder
  `WIEDEREINSTIEG.md` – das ist deine Arbeit, auch wenn sie uncommittet ist.

## 5. Werkzeuge

```bash
tools/autonom.sh              # Vorflug + Plan, ändert nichts
tools/autonom.sh --run        # Standardkette: Pins, Python-CI, Bericht ins Log
tools/autonom.sh --run --rsi  # zusätzlich eine RSI-Runde (neues Set, einmal messen)
tools/autonom.sh --status     # letzte Einträge aus AUTONOM_LOG.md
tools/rsi_loop.py --status    # Runden, Bestwert, Pins
tools/todo.sh                 # was offen ist, getrennt nach "braucht dich" / "ohne dich"
```

## 6. Zeitplan (echte Automatik)

Der Nachtlauf ist als Job im Harness eingeplant, nicht als Cron auf dem Host:

| Feld | Wert |
|---|---|
| Automatisierung | `ADC Nachtlauf (autonom)`, `aut_20f45695d001i48urXjwnqQwSM` |
| Auslöser | täglich 02:00 Europe/Berlin |
| Aktion | Prompt an diese Session mit dem Mandat oben |

Der Job startet einen Agentenlauf, der nach §2 arbeitet und am Ende in 1–3 Sätzen berichtet. Er kann
scheitern oder abbrechen; dann bleibt der Stand unverändert, weil ohne grüne Prüfung nicht committet
wird. Jeder Lauf schreibt eine Zeile in `AUTONOM_LOG.md`.

Prüfen und abschalten:

```bash
# Status des Jobs (Harness-Werkzeug)
automation.list

# Protokoll der bisherigen Läufe
tools/autonom.sh --status
```

Abschalten: `automation.delete` mit der ID oben. Der Job läuft auch dann weiter, wenn diese Session
geschlossen ist – deshalb stehen die harten Grenzen zusätzlich im Prompt selbst und nicht nur hier.

## 7. Was der Nachtlauf realistisch schafft

Er kann Prüfungen, Messungen, Dokumentation, kleine Regel-/Prompt-Änderungen mit eigenem Test und
Commits auf dem Nachtlauf-Branch erledigen. Er kann **nicht**:

- den PR mergen (S2, und CI ist bis 2026-12-01 am Abrechnungslimit),
- AK-O abschließen (zweiter unabhängiger Labeler fehlt),
- eine Confidential-Regel aufweichen, ohne dass ein unabhängiger Test sie stützt.

Wenn diese drei Punkte die einzigen offenen sind, wird ein Lauf zu Recht nur den Stand melden.
