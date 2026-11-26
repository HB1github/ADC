# linear-bridge (WP4, Prototyp)

HITL-Inbox in Linear (Sandbox-Workspace `hakanbalci`, Team `HAK`). Nur Python-Standardbibliothek.
Linear ist **nur Anzeige**. Ueber Linear wird nicht freigegeben (ADR-0035, 2026-11-26: `submit`/`approve` der Bridge entfernt); freigegeben wird im Paperclip-Plugin oder per Token mit `adc-core`. Eine manuelle Statusaenderung in Linear gilt nicht als Freigabe (die Bridge meldet `Approved` ohne `hitl_approved`-Audit als Alert).

## Dateien
- `setup_linear.py`: idempotent; legt fehlende Status (`Awaiting HITL`, `Approved`, `Merged/Released`, `Blocked`, `Rejected`), Labels (`hitl:*`, `risk:*`, `role:*`, `domain:*`, `reviewer:*`, flach benannt, keine Gruppen) und das Issue-Template „ADC HITL-Freigabe“ (Zweck, Risiko, Kosten, Rollback, Autor/Reviewer, Diff-Hash) an. Löscht/ändert nichts. `--dry-run` listet nur.
- `bridge.py`: Lesen/Polling (`poll`, alle 60 s) und `Gateway` als einziger Schreibpfad (Issue anlegen, comment, Status). Jede Mutation: Audit-Eintrag `intent` vor, `done`/`failed` nach der Mutation (`adc-core audit-append`, signiert; Audit-Fehler = keine Mutation). `Done`/`Canceled`/`Approved` werden per `set_status` abgelehnt.
- `tests/test_bridge.py`: Unit-/Integrationstests (Wegwerf-Schlüssel); `tests/e2e_linear.py`: E2E gegen die Sandbox mit Dummy-Issue.

## Konfiguration (Umgebung)
`LINEAR_KEY_FILE` (Datei mit einer `lin_api_...`-Zeile, 0600, außerhalb des Repos), `LINEAR_TEAM_KEY` (Default `HAK`), `ADC_CORE_BIN`, `ADC_AUDIT_DB`, `ADC_AUDIT_KEY_FILE` (Hex-Seed des Dienst-Signierschlüssels).

Ab dem Stichtag (ADR-0035) zaehlt eine `hitl_approved` nur, wenn `adc-core verify-approvals` sie bestaetigt: dazu `ADC_APPROVERS_FILE` (Pfad dort, wo `adc-core` laeuft, also in der VM) und `ADC_APPROVALS_FROM` (Eintragsnummer) **gemeinsam** setzen; `ADC_AUDIT_PUBKEY_FILE` ist dann Pflicht. Ungueltige Freigaben stehen als `WARN` im Log. Die Bridge prueft damit in der VM; massgeblich ist der Anker-Lauf auf dem Host (`SECURITY/anchors/README.md`).

## Tests
```
cargo build -p adc-core
ADC_CORE_BIN=$PWD/target/debug/adc-core python3 -m unittest discover -s services/linear-bridge/tests -v   # oder pytest
python3 services/linear-bridge/tests/e2e_linear.py        # nur Sandbox, legt 1 Dummy-Issue an
```

## Betrieb auf dem Host (Iteration 8)
Die VM hat kein Internet, die Bridge braucht Linear und die Audit-Kette. Deshalb laeuft sie **auf dem Host** und greift per SSH auf die VM zu: `ADC_CORE_BIN=infrastructure/vm/adc-core-vm.sh` fuehrt `adc-core` in der VM aus, `ADC_AUDIT_REMOTE=1` liest Ereignisse ueber `audit-export` (kein direkter Dateizugriff) und schreibt ueber `audit-append` (fail-closed). Pfade in `ADC_AUDIT_DB`, `ADC_AUDIT_KEY_FILE`, `ADC_AUDIT_PUBKEY_FILE` gelten in der VM.

Als Dienst: `bash infrastructure/vm/adc-install-service.sh install-bridge` (systemd-Benutzerdienst, `poll` jede Minute, Neustart bei Fehler nach 60 s, Log `~/Projekte/adc-research/bridge.log`, gemeldete Alarme in `~/Projekte/adc-research/bridge-alerted.json`). Schluessel: `~/adc-secrets/linear.token` (nur lesen). Der Dienst **schreibt** nur bei einem Alarm: Kommentar in der Linear-Aufgabe und `reconcile_alert` im Audit. Er gibt nichts frei und aendert keinen Status.

Erster Lauf (2026-11-23): nichts wartet auf Freigabe; Alarm fuer `HAK-5` (Test-Issue aus Iteration 1, in Linear "Approved", im Betriebs-Audit keine signierte Freigabe). Das ist ein bekannter Altfall, kein Angriff; Linear-Status von `HAK-5` bei Gelegenheit zuruecksetzen oder die Aufgabe schliessen.

Die Bridge prueft den Verifikationsstatus des vollstaendigen Audit-Exports. Bei einem ungueltigen oder unvollstaendigen Export bricht der Abgleich ab. Sie speichert den Alarmstatus atomar nach einem erfolgreichen Kommentar. Bei einem Absturz zwischen dem Kommentar und dem Speichern kann der Kommentar erneut erscheinen.
