---
name: ADC-Betrieb
description: ADC-Betrieb und Prüfkette – Rust in der QEMU-VM bauen, lokale CI ausführen, adc-core deployen, Audit-Kette verifizieren, Paperclip-Agenten/Worker/Bridge prüfen. Vor jeder Rust- oder Deploy-Arbeit in diesem Repo laden.
---

# ADC-Betrieb

## Grundregeln

- Host hat **kein** `cargo`. Rust läuft ausschließlich in der VM (`~/adc-build-it8`).
- Python: `./.venv/bin/python` (gitignoriert), `ADC_CORE_BIN=$PWD/target/debug/adc-core`.
- `second-brain/09-Research/QuantumAI.pdf` bleibt unversioniert; beim Staging Pfade gezielt angeben.
- Secrets nie ausgeben. Audit-Payloads enthalten nur Hashes, nie Klartext.
- Deploy nur nach grünem Lauf; vorher Backup der alten Binärdatei.

## 1. Alles prüfen (empfohlener Einstieg)

```bash
tools/ci-local.sh          # Rust (VM) + Python/Schema/Vault/BPMN
tools/ci-local.sh python   # ohne VM
```

## 2. Rust in der VM

```bash
rsync -a --exclude target --exclude .git --exclude .venv --exclude __pycache__ \
  --exclude .ruff_cache --exclude .pytest_cache --exclude .obsidian --exclude '*.pdf' \
  -e "ssh -i ~/.ssh/adc_vm_key -p 2223" ./ deb@127.0.0.1:~/adc-build-it8/

ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 \
  'cd ~/adc-build-it8 && . ~/.cargo/env && cargo fmt --check && cargo clippy --workspace -- -D warnings && cargo test --workspace'
```

Die VM-Kopie veraltet leicht (`infrastructure/vm/` fehlt dann) – **immer zuerst syncen**.

## 3. Deploy (nur nach grünem Lauf)

Immer den Release-Build installieren: Der Debug-Build braucht für die Kettenprüfung Minuten (Zeitlimit von Bridge und Plugin), der Release-Build bei 60.207 Einträgen unter 2 s.

```bash
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 'set -e
  (cd ~/adc-build-it8 && . ~/.cargo/env && cargo build --release --locked -p adc-core)
  cp -a ~/adc-wp1b/bin/adc-core ~/adc-wp1b/bin/adc-core.pre-sync-$(date +%Y%m%d)
  install -m 755 ~/adc-build-it8/target/release/adc-core ~/adc-wp1b/bin/adc-core
  sha256sum ~/adc-wp1b/bin/adc-core ~/adc-build-it8/target/release/adc-core | cut -c1-16
  ~/adc-wp1b/bin/adc-core verify --db ~/adc-wp1b/run/audit.db --pubkey-file ~/adc-wp1b/run/audit.pub
  ~/adc-wp1b/infrastructure/vm/adc-broker.sh stop; ~/adc-wp1b/infrastructure/vm/adc-broker.sh start'

scp -q -i ~/.ssh/adc_vm_key -P 2223 deb@127.0.0.1:~/adc-wp1b/bin/adc-core target/debug/adc-core
chmod +x target/debug/adc-core
```

Erwartung: gleicher Hash an beiden Stellen, `OK: N entries verified`, Broker `gestartet`.

## 4. Audit-Kette prüfen

```bash
bash infrastructure/vm/adc-core-vm.sh audit-export \
  --db /home/deb/adc-wp1b/run/audit.db --pubkey-file /home/deb/adc-wp1b/run/audit.pub --limit 20 \
  | .venv/bin/python -c '
import json,sys
d=json.load(sys.stdin)
print("verify:", d["verify"]["ok"], d["verify"]["entries"])
for e in sorted(d["events"], key=lambda x: x["seq"]):
    p=e["payload"] if isinstance(e["payload"],dict) else json.loads(e["payload"])
    print(e["seq"], e["event_type"], e["actor"], json.dumps(p)[:110])
'
```

Erwartete Actor/Events: `agent:<rolle>` mit `run_start`/`model_call`/`run_end`, `worker:<rolle>` mit `worker_run_start`/`worker_run_end`, `worker:intent` mit `model_call`, `broker` mit `broker_call`, `gateway` mit `linear_mutation`.

## 5. Dienste

```bash
systemctl --user is-active adc-worker.service adc-bridge.service
systemctl --user show adc-worker.service -p MainPID -p ActiveEnterTimestamp --no-pager
```

Die Units unter `~/.config/systemd/user/` sind die Env-Quelle (nicht `.bashrc`); `%h` muss ersetzt werden.

## 6. Agentenlauf live (VM)

```bash
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 'cd ~/adc-wp1b/run && python3 invoke.py research'
```

Paperclip-API: `http://127.0.0.1:3100` (nur in der VM), Board-Login über `~/adc-wp6/board.pw`, Firmen-ID in `~/adc-wp6/company.id`.

## Weiterlesen

- `docs/iteration-8/WIEDEREINSTIEG.md` – aktueller Stand, nächster Schritt
- `docs/iteration-8/ABNAHMEPROTOKOLL.md` – Abnahmestatus, offene Punkte
- `infrastructure/vm/README.md` – VM, Egress, `guestfwd 10.0.2.100:11434`
