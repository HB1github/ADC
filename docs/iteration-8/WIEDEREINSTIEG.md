# Wiedereinstieg in ADC

## Stand (2026-11-26): ADR-0035 ist in Betrieb

- Arbeitsbranch ist `feat/nachweisbare-freigaben` (bis `3a2dec3` plus ggf. Doku), **nicht gepusht**. Er baut auf den offenen PRs [#33](https://github.com/HB1github/ADC/pull/33) und [#34](https://github.com/HB1github/ADC/pull/34) (auf #33 gestapelt) auf; `main` steht auf `91e46ea`. Den Stand gemäß [AGENTS.md](../../AGENTS.md) erneut prüfen.
- [ADR-0035](../../DECISIONS/ADR-0035-nachweisbare-freigaben.md) (nachweisbare Freigaben), Schritte 1–7 sind umgesetzt und deployt. Freigaben prüft und schreibt allein `adc-core` (`approve`, `approve-passkey`); `verify-approvals` prüft ab **Stichtag 60210** nach, auf dem Host stündlich mit Hakans `~/adc-anchor/approvers.json`.
- Zuletzt geprüft: Kette 60.214 Einträge verifiziert und geankert; Proben `h7-token` (seq 60212) und `h7-passkey` (60214) gültig, Wiederholung abgelehnt (60213). `adc-core` Release `d9c132e5` in der VM, in `target/debug/` und `~/adc-anchor/bin/`.
- `tools/ci-local.sh` war zuletzt bei Schritt 6 vollständig grün (Plugin 51 + 3 übersprungen, Python 288 + 1 übersprungen). Die 3 Bundle-Tests brauchen `dist/` und liefen beim Deployment in der VM.

**Vorsicht im Betrieb**

- Bridge-Dienst und Anker-Timer laufen **direkt aus diesem Arbeitsbaum**. Ein Branch-Wechsel oder eine Änderung an `bridge.py` bzw. `tools/audit_anchor_host.py` ist sofort bzw. beim nächsten Start live.
- `infrastructure/vm/test_inbox_e2e.py` **nie gegen die Produktionsinstanz** laufen lassen: er löscht das Plugin mit `purge=true`, also auch den registrierten Passkey.
- `approversFile` ist per API gesetzt; das gespeicherte Plugin-Manifest kennt das Feld noch nicht. Nach Speichern in der Einstellungsseite prüfen, ob es noch gesetzt ist.
- Stichtag und `approvers.json`-Pfad stehen in `~/adc-anchor/approvals.from` und in der Bridge-Unit (auch in `infrastructure/systemd/adc-bridge.service`).
- Rückweg samt Sicherungen: ADR-0035, Abschnitt 7, Schritt 7.

**Offen**

1. `Fortsetzen` ist nur in Tests geprüft, noch nicht im Betrieb.
2. Push und PR für den Branch (auf #34 gestapelt) nur auf Auftrag.
3. ADR-0035 Abschnitt 6: eine übernommene VM kann weiterhin handeln (Option C, getrennte Benutzer, ist als eigene Entscheidung vorgemerkt); die Passkey-Abfrage zeigt die Aktion nicht; kein Agent erzeugt selbst `hitl_request`.
4. Befunde aus `fix/audit-betrieb`, in dieser Arbeit nicht behandelt und nicht neu geprüft: Broker glaubt die Rolle; Worker liest Host-Pfade aus dem Aufgabentext; Embeddings umgehen die Allowlist; Lücken und Fehlalarme in den Klassifizierer-Regeln; Agenten-Statistik nutzt noch das 1000er-Fenster.
5. Host-Anker mit Hakans eigenem Schlüssel (Variante A) ist offen, siehe [Anker-Doku](../../SECURITY/anchors/README.md).

## Codex-Anpassungen (2026-11-24, committet am 2026-11-26)

- [AGENTS.md](../../AGENTS.md) enthält Wiedereinstieg, VM- und CI-Regeln. `.agents/skills/adc-betrieb` verlinkt auf den gemeinsamen OpenCode-Skill. [.codex/agents/adc-review.toml](../../.codex/agents/adc-review.toml) verweist auf die vorhandene Review-Prüfliste. Der Agent arbeitet nach einem Leseauftrag und erbt die technischen Rechte der Hauptsession.
- Skill-Validierung, Linkziel, TOML und `git diff --check` waren erfolgreich. Codex führt `adc-betrieb` inzwischen im Skill-Katalog. Die Erkennung des Reviewers in einer neuen Session steht noch aus. Für die Konfigurationsänderungen lief keine ADC-CI.
- Dazu gehört auch der OpenCode-Befehl `.opencode/command/skills.md`. `QuantumAI.pdf` ist gitignoriert. Nur auf ausdrücklichen Auftrag committen oder pushen.

Startprompt im Repo: „Lies AGENTS.md und docs/iteration-8/WIEDEREINSTIEG.md. Prüfe Git- und PR-Stand. Melde in höchstens fünf Zeilen den Stand, den offenen Punkt und den nächsten Schritt. Ändere nichts.“

## Früherer Stand (2026-11-24)

- Iteration 8 ist gemergt ([PR #32](https://github.com/HB1github/ADC/pull/32), Squash `2921328`).
- Alle Prüfungen grün, gebündelt über `tools/ci-local.sh`: Rust in der VM (79 Tests, `fmt`/`clippy -D warnings`), Python 77 Tests + 1 übersprungen (E2E braucht Paperclip-Umgebung), Rollen-Check, Vault-Check, beide BPMN.
- **Runtime angeglichen (damals):** `~/adc-wp1b/bin/adc-core` = VM-Build = `target/debug/adc-core` (sha256 `24880b55`), Backup `adc-core.pre-sync-20261123`. Audit-Kette `OK: 571 entries verified`.
- **Beide Durchsetzungslücken sind geschlossen** (nachgewiesen, nicht nur behauptet):
  - *Broker:* läuft mit `roles_file`, alle vier Agenten tragen `ADC_BRAIN_SOCKET`/`ADC_ROLES_FILE` in ihrer `adapterConfig`. Am laufenden Socket abgelehnt: `class_exceeds_role`, `tool_not_in_role`, `role_inactive`, `role_unknown`, `role_missing`. Ein `ceo`-Lauf erzeugte `broker_call deny tool_not_in_role` mit der `run_id` des Laufs.
  - *Worker-Audit:* `adc_intent.py` schreibt `model_call`, `adc_worker.py` schreibt `worker_run_start`/`worker_run_end` (fail-closed: Aufgabe bleibt offen, wenn das Audit nicht erreichbar ist). Live belegt mit ADC-28 und ADC-29; die `run_id` wird seit `bf626ca` durchgereicht.
- **ADR-0031 `accepted`, Nachtrag Router-Default:** Klassifizierer und Probes laufen mit `gemma4:e4b` statt `qwen3.5:9b` (`e11fed3`). Grund: `qwen3.5:9b` ist kein Modell der Option B und erzwang bei `MAX_LOADED_MODELS=1` einen Modellwechsel gegen das Rollenmodell.
- **Neu:** `adc-core classify-rules` (Regelprüfung ohne Audit-DB/Modell), `tools/ci-local.sh` (lokale CI inkl. Rust in der VM), Skill `adc-betrieb` und Subagent `adc-review` unter `.opencode/`.
- Altfall `HAK-5` erledigt (Status `Rejected`, Label `hitl:rejected`); `bridge-alerted.json` geleert, Backup `.bak`.
- ROADMAP/ARCHITECTURE stehen auf aktiv, das [Abnahmeprotokoll](ABNAHMEPROTOKOLL.md) ist nachgezogen.

## Offen: GitHub-CI

Die Checks liefen seit PR #32 nicht, weil GitHub die Jobs vor dem Start blockierte (privates Repo, Free-Plan; die Meldung nennt Ausgabenlimit **und** fehlgeschlagene Zahlungen). Stand auf <https://github.com/settings/billing/summary> prüfen; der Minutenzähler springt am 1. des Monats 00:00 UTC zurück. Danach nachziehen:

```bash
gh run list --limit 5
gh run rerun <run_id> --failed   # oder einen neuen Commit anstoßen
```

Bis dahin ersetzt `tools/ci-local.sh` den Lauf. Der Plugin-Job in `ci.yml` baut seit ADR-0035 `adc-core` und ist auf GitHub noch nie gelaufen. gitleaks (8.30.1, lokal) lief zuletzt am 2026-11-26 für die Commits von PR #34; die ADR-0035-Commits sind damit noch nicht geprüft (Stand der Projektnotizen).

## Ältere Vorschläge (2026-11-24, nicht neu geprüft)

1. **Holdout gegen die volle Pipeline** – prüfen, was davon nach den Nachtläufen (PR #33) noch offen ist.
2. **Doku-Drift** – `infrastructure/vm/README.md` (Modell in der Agententabelle, Ollama-Adresse).
3. **Budget je Rolle** – erst sinnvoll mit externen Tiers.

Der Terminal-Token-Test (H6) ist erledigt. Die nächste Iteration (Thema/Umfang) entscheidet Hakan.

## Umgebung (Merken)

- Host: Debian, kein `cargo`, Python nur als `python3` bzw. `./.venv/bin/python`. `target/debug/adc-core` ist die Kopie der **deployten** Binärdatei; der volle Lauf von `tools/ci-local.sh` legt den frisch gebauten Stand unter `target/ci/` ab und testet Python dagegen.
- Alles prüfen: `tools/ci-local.sh` (Rust in der VM + Python); nur Python: `tools/ci-local.sh python`.
- Rust direkt in der VM:

```bash
rsync -a --exclude target --exclude .git --exclude .venv --exclude __pycache__ \
  --exclude .ruff_cache --exclude .pytest_cache --exclude .obsidian --exclude '*.pdf' \
  -e "ssh -i ~/.ssh/adc_vm_key -p 2223" ./ deb@127.0.0.1:~/adc-build-it8/
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 \
  'cd ~/adc-build-it8 && . ~/.cargo/env && cargo fmt --check && cargo clippy --workspace -- -D warnings && cargo test --workspace'
```

- QEMU: `/home/hb/adc-vm.qcow2` (Symlink auf `/home/hb/VMs/adc-vm.qcow2`), `restrict=on`, SSH `:2223`, Ollama über `guestfwd 10.0.2.100:11434`.
- Host-Dienste `adc-worker.service`, `adc-bridge.service` und `adc-anchor.timer` sind aktiv; ihre Umgebungsvariablen stehen in den Units unter `~/.config/systemd/user/`, Schlüssel in `~/adc-secrets`. In der Shell ist davon nichts exportiert, die Units sind die Env-Quelle (`%h` ersetzen).
- Deploy: Backup nach `~/adc-wp1b/bin/adc-core.pre-sync-<datum>`, dann `install`, Hash vergleichen, Broker neu starten – Rezept in der Skill `adc-betrieb`.
- Die lokale `QuantumAI.pdf` bleibt unversioniert (`.gitignore`).

Weitere Details im [Abnahmeprotokoll](ABNAHMEPROTOKOLL.md), im [Betriebseinstieg](ERSTE_AUFGABE.md) und in der [Bridge-Dokumentation](../../services/linear-bridge/README.md).
