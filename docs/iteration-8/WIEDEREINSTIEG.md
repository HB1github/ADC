# Wiedereinstieg in ADC

## Stand (2026-11-24)

- Iteration 8 ist gemergt ([PR #32](https://github.com/HB1github/ADC/pull/32), Squash `2921328`). Danach acht Commits, HEAD **`72e4264`**, Arbeitsbaum sauber, nur `main` lokal und remote.
- Alle Prüfungen grün, gebündelt über `tools/ci-local.sh`: Rust in der VM (79 Tests, `fmt`/`clippy -D warnings`), Python 77 Tests + 1 übersprungen (E2E braucht Paperclip-Umgebung), Rollen-Check, Vault-Check, beide BPMN.
- **Runtime angeglichen:** `~/adc-wp1b/bin/adc-core` = VM-Build = `target/debug/adc-core` (sha256 `24880b55`), Backup `adc-core.pre-sync-20261123`. Audit-Kette `OK: 571 entries verified`.
- **Beide Durchsetzungslücken sind geschlossen** (nachgewiesen, nicht nur behauptet):
  - *Broker:* läuft mit `roles_file`, alle vier Agenten tragen `ADC_BRAIN_SOCKET`/`ADC_ROLES_FILE` in ihrer `adapterConfig`. Am laufenden Socket abgelehnt: `class_exceeds_role`, `tool_not_in_role`, `role_inactive`, `role_unknown`, `role_missing`. Ein `ceo`-Lauf erzeugte `broker_call deny tool_not_in_role` mit der `run_id` des Laufs.
  - *Worker-Audit:* `adc_intent.py` schreibt `model_call`, `adc_worker.py` schreibt `worker_run_start`/`worker_run_end` (fail-closed: Aufgabe bleibt offen, wenn das Audit nicht erreichbar ist). Live belegt mit ADC-28 und ADC-29; die `run_id` wird seit `bf626ca` durchgereicht.
- **ADR-0031 `accepted`, Nachtrag Router-Default:** Klassifizierer und Probes laufen mit `gemma4:e4b` statt `qwen3.5:9b` (`e11fed3`). Grund: `qwen3.5:9b` ist kein Modell der Option B und erzwang bei `MAX_LOADED_MODELS=1` einen Modellwechsel gegen das Rollenmodell.
- **Neu:** `adc-core classify-rules` (Regelprüfung ohne Audit-DB/Modell), `tools/ci-local.sh` (lokale CI inkl. Rust in der VM), Skill `adc-betrieb` und Subagent `adc-review` unter `.opencode/`.
- Altfall `HAK-5` erledigt (Status `Rejected`, Label `hitl:rejected`); `bridge-alerted.json` geleert, Backup `.bak`.
- ROADMAP/ARCHITECTURE stehen auf aktiv, das [Abnahmeprotokoll](ABNAHMEPROTOKOLL.md) ist nachgezogen.

## Offen: GitHub-CI

Die Checks liefen seit PR #32 nicht, weil GitHub die Jobs vor dem Start wegen Abrechnung/Ausgabenlimit blockierte (privates Repo, Free-Plan, 2.000 Minuten). Der Zähler springt am **1. des Monats 00:00 UTC** zurück (2026-12-01 01:00 Berlin); exaktes Datum auf <https://github.com/settings/billing/summary>. Danach auf `main` nachziehen:

```bash
gh run list --branch main --limit 5
gh run rerun <run_id> --failed   # oder einen neuen Commit anstoßen
```

Bis dahin ersetzt `tools/ci-local.sh` den Lauf. `infrastructure/vm` ist jetzt auch in der CI (`54486a0`) – vorher liefen 40 Tests dort nie.

## Nächster Block (Vorschlag)

Keine Durchsetzungslücke mehr offen; die Kandidaten sind Doku und Restpunkte:

1. **Terminal-Token-Test (H6)** – Hakans eigener Schritt mit seinem Schlüssel, letzter offener Punkt aus AK-R.
2. **Holdout gegen die volle Pipeline** – die 97,1 % für `gemma4:e4b` stammen aus dem F1-Screening, nicht aus Regeln + Probes + Modell. Das ist der saubere Abschluss von AK-O.
3. **Doku-Drift** – `infrastructure/vm/README.md` nennt noch `qwen3.5:9b` in der Agententabelle und schreibt von `10.0.2.2` statt `10.0.2.100`.
4. **Budget je Rolle** – bleibt sinnlos, solange `EXTERNAL_TIERS_ACTIVE = false`; erst mit externen Tiers anfangen.

Nichts davon braucht eine Architekturentscheidung; die nächste Iteration (Thema/Umfang) entscheidet Hakan.

## Umgebung (Merken)

- Host: Debian, kein `cargo`. Python mit `./.venv/bin/python` und `ADC_CORE_BIN=$PWD/target/debug/adc-core` (Kopie aus der VM, nach Rust-Änderungen neu holen).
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
- Host-Dienste `adc-worker.service` und `adc-bridge.service` sind aktiv; ihre Umgebungsvariablen stehen in den Units unter `~/.config/systemd/user/`, Schlüssel in `~/adc-secrets`. In der Shell ist davon nichts exportiert, die Units sind die Env-Quelle (`%h` ersetzen).
- Deploy: Backup nach `~/adc-wp1b/bin/adc-core.pre-sync-<datum>`, dann `install`, Hash vergleichen, Broker neu starten – Rezept in der Skill `adc-betrieb`.
- Die lokale `QuantumAI.pdf` bleibt unversioniert (`.gitignore`).

Weitere Details im [Abnahmeprotokoll](ABNAHMEPROTOKOLL.md), im [Betriebseinstieg](ERSTE_AUFGABE.md) und in der [Bridge-Dokumentation](../../services/linear-bridge/README.md).
