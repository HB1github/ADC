# infrastructure/vm

## Audit-Wrapper fuer Paperclip-Agentenlaeufe (AK8)

`adc_audited_run.py --role research|qm` ersetzt im `process`-Adapter den direkten Aufruf von `adc_ollama_agent.py`.
Je Lauf signierte Eintraege via `adc-core audit-append`: `run_start`, `model_call` (Modell, Endpoint, Datenklasse, Tier,
SHA-256 von Prompt/Antwort), `run_end` bzw. `run_failed`. Nie Klartext. Scheitert `run_start`, startet der Agent nicht.

Env: `ADC_AUDIT_DB`, `ADC_AUDIT_KEY_FILE` (Seed-Hex, wie `audit-append --audit-key-file`; in der VM nur Wegwerf-Schluessel,
Produktivschluessel/H6 nie), `ADC_CORE_BIN`, optional `ADC_AGENT`, `ADC_DATA_CLASS` (Default `Internal`).

Pruefen: `adc-core verify --db $ADC_AUDIT_DB --pubkey $(adc-core pubkey < keyfile)` (Exit 0 ok, 1 manipuliert).
Tests (Fake-Agent, kein Ollama): `ADC_CORE_BIN=<release-binary> python3 -m unittest infrastructure/vm/test_audited_run.py`.
Grenze: Kettenende-Abschneiden ohne externen Kopf-Hash-Anker nicht erkennbar (SECURITY/crypto-notes.md).

## WP1b: Paperclip-Agenten auf Audit-Wrapper umgestellt (2026-11-21, nur VM `~/adc-wp1b`)

Umstellung per Paperclip-API (`PATCH /api/agents/{id}` mit `adapterConfig`, `replaceAdapterConfig=true`, Board-Session Dummy-Konto), keine Direktmanipulation der Embedded-DB. `command` bleibt `/usr/bin/python3`, `args` = `adc_audited_run.py --role research|qm`; neue Env im Adapter: `ADC_AUDIT_DB`, `ADC_AUDIT_KEY_FILE` (Wegwerf-Seed `~/adc-wp1b/run/audit.key`, 0600, nur VM), `ADC_CORE_BIN`, `ADC_AGENT`, `ADC_DATA_CLASS=Internal`. Instanz unveraendert `authenticated`/`private`/Loopback, Adapter bleibt `process`.

- Backup vorab: kaltes Home-Tar `~/adc-wp1b/backup/paperclip-home-pre-wp1b.tar` (sha256 `d7400f47…5b63a`, Manifest `afe6db85…93175`) + `agents-pre.json` (sha256 `90c5b272…bedee`; API redigiert Env-Werte, daher ist das Tar das massgebliche Backup).
- Lauf je Agent per `POST /api/agents/{id}/heartbeat/invoke`, beide `succeeded`, exit 0. `adc-core verify` -> `OK: 6 entries verified`, Exit 0 (3 Eintraege je Lauf: run_start, model_call, run_end). Paperclip-Run-ID == `run_id` im Payload (Wrapper liest `PAPERCLIP_RUN_ID`, vom process-Adapter gesetzt):

| Agent | Paperclip-Run-ID | Kette seq | Modell (Lauf 2026-11-21) |
|---|---|---|---|
| research | `1723e630-5370-4172-96ee-1a0781f60a62` | 1-3 | qwen3.5:9b |
| qm | `9be5dee5-530b-426b-ad07-c98677abeff0` | 4-6 | qwen3.5:4b |

- Die Modellspalte haelt fest, womit diese Laeufe am 2026-11-21 liefen; sie ist bewusst historisch. Aktuell gilt ADR-0031 (Option B): research `qwen3.5:4b`, qm `gemma4:e4b` (`ROLES` in `adc_ollama_agent.py`), Router-Default `gemma4:e4b`.

- Egress (`egress-check.sh`): vorher 15 s exit 0; nachher 20 s exit 0; waehrend der Laeufe (240 s) exit 3 mit 2 `VIOLATION` (`74.161.79.192:443`, `146.75.118.137:443`, 01:40:51-52, Prozess bei Erfassung bereits beendet, Name leer). Die Agentenlaeufe lagen 01:40:36-38 und 01:43:46-50, im Kern nur `10.0.2.2:11434` (ALLOW; damals gueltige Adresse, seit WP8 siehe unten `10.0.2.100`). Die Treffer liegen zwischen den Laeufen und stammen sehr wahrscheinlich von parallelen Arbeiten in der geteilten VM (Cargo/pip-Downloads anderer Pakete); nicht belegt, da PID verschwunden. [OFFEN] sauberer Wiederholungslauf in ruhiger VM, falls Hakan strikte Attribution will.
- Rollback: `PATCH` mit Original-Config (direkter `adc_ollama_agent.py`) -> API-Config identisch zu `agents-pre.json` (redigierter Vergleich `True`); danach Wrapper-Config wieder gesetzt (Endzustand: Wrapper aktiv, Paperclip gestoppt). Voll-Restore per `rollback-test.sh restore` aus dem Tar wurde nicht erneut ausgefuehrt (in WP6 belegt); Tar-Hash geprueft. Annahme: Env-Originalwerte `ADC_WP6_DIR=/home/deb/adc-wp6`, `DO_NOT_TRACK=1`, `PAPERCLIP_TELEMETRY_DISABLED=1` (API redigiert).
- Hilfsskripte (nur VM): `~/adc-wp1b/run/{patch.py,invoke.py,cmp.py,start.sh}`; Paperclip braucht Node 24 (`~/opt/node/bin`), System-Node 20 fehlt `node:sqlite`. Sign-in ist rate-limitiert (429 bei schnellen Wiederholungen).

## Klassifizierung im Agentenlauf (WP4 Iteration 3, advisory)
`adc_ollama_agent.py` ruft vor dem Modellaufruf `adc-core classify` (Prompt auf stdin) auf; dies schreibt `classify_decision` (mit `run_id`, Hash des Prompts = `prompt_sha256` des spaeteren `model_call`) und die zugehoerigen `route_decision`/`model_call`-Eintraege in dieselbe signierte Kette. Die ermittelte Klasse steht im `model_call` des Wrappers (`data_class`, `class_reason`). Fail-closed: Fehler -> `Restricted`. Modus ist advisory (erfassen, nicht blockieren; alle Laeufe T0). Abschalten: `ADC_CLASSIFY=0`. Beleg E2E (VM, Wegwerf-Key): 8 Eintraege, `adc-core verify` OK.

## Egress erzwungen (WP8 Iteration 3, 2026-11-21)
VM-Start mit QEMU-`restrict=on` (Rueckweg: Snapshot `adc-it3-pre-egress-2026-11-21` oder alter Startbefehl mit `-nic user,hostfwd=tcp:127.0.0.1:2223-:22`):
```
qemu-system-x86_64 -name adc-vm -enable-kvm -cpu host -smp 6 -m 16G -machine q35 \
  -drive file=/home/hb/adc-vm.qcow2,format=qcow2,if=virtio \
  -nic "user,restrict=on,hostfwd=tcp:127.0.0.1:2223-:22,guestfwd=tcp:10.0.2.100:11434-cmd:socat - TCP:127.0.0.1:11434" \
  -vnc 127.0.0.1:1
```
Die VM erreicht nur noch Host-Ollama ueber `10.0.2.100:11434` (guestfwd mit `cmd:socat`, ein Prozess je Verbindung; die TCP-Variante `-tcp:` erlaubt nur eine Verbindung gleichzeitig und haengt bei parallelen Agenten). `10.0.2.2` wird nicht mehr erreicht (`guestfwd` akzeptiert diese Adresse nicht); Code, Agent und egress-check nutzen `10.0.2.100:11434`. Belege: pypi/github/debian aus der VM: kein Zugang (000); 3 parallele Ollama-Aufrufe ok; Agentenlaeufe mit classify + verify OK (62 Eintraege); egress-check 90 s Exit 0. Paketinstallation und Downloads jetzt nur noch ueber den Host (Dateien per scp in die VM) oder durch zeitweises Starten ohne `restrict`.
