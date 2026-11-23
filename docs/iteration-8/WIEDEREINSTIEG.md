# Wiedereinstieg in ADC

## Stand (2026-11-23, nach Merge)

- Iteration 8 ist gemergt: [PR #32](https://github.com/HB1github/ADC/pull/32) als Squash auf `main`, HEAD `2921328`. Arbeitsbaum sauber.
- Die PRs #28–#31 (Worker-Dienst, Ethereum/Silber, Folgefragen, Linear-Bridge im Betrieb) waren vollständig in #32 enthalten und sind geschlossen.
- Remote-Branches `iteration-8-*` und der lokale Branch `iteration-8-integration-lokal` sind gelöscht; lokal und remote existiert nur noch `main`.
- Altfall `HAK-5` ist erledigt: Status `Rejected`, Label `hitl:rejected`. Die Bridge meldet `{"awaiting_hitl": [], "anomalies": []}`; `bridge-alerted.json` ist geleert (Backup `bridge-alerted.json.bak`), damit eine spätere Wiederholung wieder gemeldet würde.
- Lokale Prüfung ist grün (Rust in der VM `~/adc-build-it8`, Python im Host-`.venv`): `cargo fmt`/`clippy`/`test`, `ruff`, 37 Tests + 38 Subtests, Rollen-Check, Vault-Check, beide BPMN.

## Offen: GitHub-CI

Alle zwölf Checks an #32 waren rot, **ohne Testergebnisse** – GitHub blockierte die Jobs vor dem Start wegen Abrechnung/Ausgabenlimit. Das Repo ist privat, Plan GitHub Free (2.000 Minuten bzw. 12 USD Compute pro Monat). Der Zähler springt zum Beginn des Abrechnungszeitraums zurück, bei Free-Personal-Accounts am **1. des Monats 00:00 UTC** (also 2026-12-01 01:00 Berlin). Das exakte Datum steht oben auf <https://github.com/settings/billing/summary> ("Included usage will reset on ...").

Der Merge war ohne Branch-Schutz möglich, weil GitHub Free keinen für private Repos anbietet. Nach dem Reset die Checks auf `main` nachziehen:

```bash
gh run list --branch main --limit 5
gh run rerun <run_id> --failed   # oder einen neuen Commit anstoßen
```

## Nächster Block

Zwei offene Durchsetzungslücken, beide aus dem Abnahmeprotokoll:

1. **Broker im Paperclip-Betrieb** – `roles_file` ist im laufenden Betrieb nicht gesetzt; die Rollen werden bisher nur im Plugin und im Broker-Test erzwungen.
2. **Worker an das Agenten-Audit** anschließen – `adc-worker` und der Intent-Router laufen auf dem Host direkt gegen Ollama und erzeugen keine `run_start`/`model_call`-Einträge.

Beides braucht eine Architekturentscheidung durch Hakan.

## Umgebung (Merken)

- Host: Debian, kein `cargo`. Python-Prüfungen mit `./.venv/bin/python` (gitignoriert) und `ADC_CORE_BIN=$PWD/target/debug/adc-core`; die Binärdatei ist eine Kopie aus der VM.
- Rust: nur in der VM (`cargo 1.100.0`). Prüflauf:

```bash
rsync -a --exclude target --exclude .git --exclude .venv --exclude __pycache__ \
  --exclude .ruff_cache --exclude .pytest_cache --exclude .obsidian --exclude '*.pdf' \
  -e "ssh -i ~/.ssh/adc_vm_key -p 2223" ./ deb@127.0.0.1:~/adc-build-it8/
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 \
  'cd ~/adc-build-it8 && . ~/.cargo/env && cargo fmt --check && cargo clippy --workspace -- -D warnings && cargo test --workspace'
```

- QEMU: `/home/hb/adc-vm.qcow2` (Symlink auf `/home/hb/VMs/adc-vm.qcow2`), `restrict=on`, SSH `:2223`, Ollama über `guestfwd 10.0.2.100:11434`.
- Host-Dienste `adc-worker.service` und `adc-bridge.service` sind aktiv; ihre Umgebungsvariablen stehen in den Units unter `~/.config/systemd/user/`, Schlüssel in `~/adc-secrets`. In der Shell ist davon nichts exportiert.
- Die lokale `QuantumAI.pdf` bleibt unversioniert und ist jetzt in `.gitignore` eingetragen.

Weitere Details stehen im [Abnahmeprotokoll](ABNAHMEPROTOKOLL.md), im [Betriebseinstieg](ERSTE_AUFGABE.md) und in der [Bridge-Dokumentation](../../services/linear-bridge/README.md).
