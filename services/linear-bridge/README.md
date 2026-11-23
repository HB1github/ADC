# linear-bridge (WP4, Prototyp)

HITL-Inbox in Linear (Sandbox-Workspace `hakanbalci`, Team `HAK`). Nur Python-Standardbibliothek.
Linear ist Anzeige/Inbox; maßgeblich ist das signierte Token (ADR-S7). Eine manuelle Statusänderung in
Linear gilt nicht als Freigabe (die Bridge meldet `Approved` ohne `hitl_approved`-Audit als Alert).

## Dateien
- `setup_linear.py`: idempotent; legt fehlende Status (`Awaiting HITL`, `Approved`, `Merged/Released`, `Blocked`, `Rejected`), Labels (`hitl:*`, `risk:*`, `role:*`, `domain:*`, `reviewer:*`, flach benannt, keine Gruppen) und das Issue-Template „ADC HITL-Freigabe“ (Zweck, Risiko, Kosten, Rollback, Autor/Reviewer, Diff-Hash) an. Löscht/ändert nichts. `--dry-run` listet nur.
- `bridge.py`: Lesen/Polling (`poll`, alle 60 s) und `Gateway` als einziger Schreibpfad (comment, Status, HITL-Labels, Issue anlegen, approve). Jede Mutation: Audit-Eintrag `intent` vor, `done`/`failed` nach der Mutation (`adc-core audit-append`, signiert; Audit-Fehler = keine Mutation). `Approved` nur über `Gateway.approve` nach erfolgreichem `adc-core approve`; `Done`/`Canceled`/`Approved` per `set_status` abgelehnt. Diff-Hash und Autor kommen aus dem Audit (`hitl_submitted`), nicht aus dem Issue-Text.
- `tests/test_bridge.py`: Unit-/Integrationstests (Wegwerf-Schlüssel); `tests/e2e_linear.py`: E2E gegen die Sandbox mit Dummy-Issue.

## Konfiguration (Umgebung)
`LINEAR_KEY_FILE` (Datei mit einer `lin_api_...`-Zeile, 0600, außerhalb des Repos), `LINEAR_TEAM_KEY` (Default `HAK`), `ADC_CORE_BIN`, `ADC_AUDIT_DB`, `ADC_AUDIT_KEY_FILE` (Hex-Seed des Dienst-Signierschlüssels), `ADC_APPROVER_PUBKEY_FILE` (z. B. `SECURITY/keys/hakan_signing.pub.hex`), `ADC_APPROVER_ID` (Default `hakan`).

## Tests
```
cargo build -p adc-core
ADC_CORE_BIN=$PWD/target/debug/adc-core python3 -m unittest discover -s services/linear-bridge/tests -v   # oder pytest
python3 services/linear-bridge/tests/e2e_linear.py        # nur Sandbox, legt 1 Dummy-Issue an
```

## Echte Abnahme-Signatur (führt Hakan selbst aus; der Agent liest den Privatschlüssel nie)
Der Seed (32 Byte) wird nur per Pipe übergeben. Annahme: `hakan_signing.pem` ist ein PKCS#8-Ed25519-Schlüssel (DER = 16 Byte Präfix + 32 Byte Seed).
```
# 1. Schlüssel prüfen: muss SECURITY/keys/hakan_signing.pub.hex entsprechen
openssl pkey -in ~/adc-secrets/hakan_signing.pem -outform DER | tail -c 32 | xxd -p -c 64 \
  | adc-core pubkey --key-stdin | diff - SECURITY/keys/hakan_signing.pub.hex
# 2. Token für Issue + Diff-Hash aus der HITL-Inbox/dem Audit (hitl_submitted) signieren
openssl pkey -in ~/adc-secrets/hakan_signing.pem -outform DER | tail -c 32 | xxd -p -c 64 \
  | adc-core sign-approval --issue HAK-<n> --diff-hash sha256:<hex> --approver hakan --ttl-secs 3600 --key-stdin > token.json
# 3. Übergang Awaiting HITL -> Approved (prüft Signatur, Hash, Ablauf, Nonce, Selbstfreigabe)
python3 services/linear-bridge/bridge.py approve HAK-<n> --token-file token.json
```
Token = Ed25519 über (issue_id, diff_hash, approver, nonce, expires) mit Längenpräfix und Domain-Tag `adc-hitl-v1`; max. 7 Tage TTL; Nonce einmalig (Tabelle `hitl_nonce` in der Audit-DB).


## Betrieb auf dem Host (Iteration 8)
Die VM hat kein Internet, die Bridge braucht Linear und die Audit-Kette. Deshalb laeuft sie **auf dem Host** und greift per SSH auf die VM zu: `ADC_CORE_BIN=infrastructure/vm/adc-core-vm.sh` fuehrt `adc-core` in der VM aus, `ADC_AUDIT_REMOTE=1` liest Ereignisse ueber `audit-export` (kein direkter Dateizugriff) und schreibt/prueft ueber `audit-append`/`approve` (fail-closed). Pfade in `ADC_AUDIT_DB`, `ADC_AUDIT_KEY_FILE`, `ADC_AUDIT_PUBKEY_FILE` gelten in der VM.

Als Dienst: `bash infrastructure/vm/adc-install-service.sh install-bridge` (systemd-Benutzerdienst, `poll` jede Minute, Neustart bei Fehler nach 60 s, Log `~/Projekte/adc-research/bridge.log`, gemeldete Alarme in `~/Projekte/adc-research/bridge-alerted.json`). Schluessel: `~/adc-secrets/linear.token` (nur lesen). Der Dienst **schreibt** nur bei einem Alarm: Kommentar in der Linear-Aufgabe und `reconcile_alert` im Audit. Er gibt nichts frei und aendert keinen Status.

Erster Lauf (2026-11-23): nichts wartet auf Freigabe; Alarm fuer `HAK-5` (Test-Issue aus Iteration 1, in Linear "Approved", im Betriebs-Audit keine signierte Freigabe). Das ist ein bekannter Altfall, kein Angriff; Linear-Status von `HAK-5` bei Gelegenheit zuruecksetzen oder die Aufgabe schliessen.

Die Bridge prueft den Verifikationsstatus des vollstaendigen Audit-Exports. Bei einem ungueltigen oder unvollstaendigen Export bricht der Abgleich ab. Sie speichert den Alarmstatus atomar nach einem erfolgreichen Kommentar. Bei einem Absturz zwischen dem Kommentar und dem Speichern kann der Kommentar erneut erscheinen.
