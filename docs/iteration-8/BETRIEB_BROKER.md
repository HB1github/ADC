# Broker im Paperclip-Betrieb (Iteration 8, Stand 2026-11-23)

Der Credential-Broker laeuft als Dienst in der VM; die Agenten `research` und `qm` greifen auf das Second Brain nur ueber ihn zu (Rollenpruefung, Klassengrenze, Audit).

## Aufbau
- Dienst: `~/adc-wp1b/infrastructure/vm/adc-broker.sh start|stop|status` (in der VM, wird von `infrastructure/vm/adc-up.sh` mitgestartet). Socket `~/adc-wp1b/run/broker/b.sock`, Konfiguration und `roles.json` in `~/adc-wp1b/run/broker/` (0600), Brain-Grenze `max_class = Internal` (hoechste Freigabe der aktiven Rollen).
- Agenten: `adc_agent_env.py add|remove [Rolle ...]` traegt `ADC_BRAIN_SOCKET` und `ADC_ROLES_FILE` in die `adapterConfig` ein (Board-Anmeldung ueber `~/adc-wp6/board.pw`, wird nie ausgegeben).
- Rollen: `AGENTS/roles.json` (aus den Rollen-YAMLs, `tests/roles/build_roles.py`).

## Nachweis (VM, echte Laeufe)
| Pruefung | Ergebnis |
|---|---|
| Direkter Broker-Test: research Internal | ok (3 Treffer, nur Internal) |
| research mit Klasse Restricted | `denied:class_exceeds_role` |
| unbekannte Rolle / inaktive Rolle (`development`) / ohne Rolle | `denied:role_unknown` / `denied:role_inactive` / `denied:role_missing` |
| Rolle ohne Brain-Tool (`ceo`) | `denied:tool_not_in_role` |
| `brain.read` mit `../../etc/passwd` | `denied:path_invalid` |
| Paperclip-Lauf `research` | `brain_search` (4 Treffer), `broker_call allow role research_innovation`, `classify_decision`, `run_end` |
| Paperclip-Lauf `qm` | `brain_search` (4 Treffer), `broker_call allow role qm` |
| Audit-Kette | `OK: 155 entries verified` |

## Befunde beim Einrichten (offen berichtet)
1. Das in der VM installierte `adc-core` (21.11.) hatte **keinen Rollen-Code**; Rollen wurden nirgends erzwungen. Neu gebaut aus `main` (Release, offline) und installiert.
2. Der in der VM installierte Agent `adc_ollama_agent.py` war eine **alte Fassung ohne Second-Brain-Anbindung**. Durch die aktuelle Fassung ersetzt.
3. Der Second-Brain-Index hatte keine Modell-Metadaten (`index_no_metadata`) und wurde mit `--rebuild` neu aufgebaut (14 Chunks, 1 Notiz ohne Frontmatter uebersprungen, 1 Notiz als Injection-Verdacht markiert).
4. `~/adc-wp6/board.pw` fehlte nach der Rotation; von Hakan neu abgelegt (0600, nur in der VM).

## Rollback
- Snapshot der VM vorher: `adc-it8-pre-broker-2026-11-23` (VM aus, `qemu-img snapshot -a adc-it8-pre-broker-2026-11-23 /home/hb/VMs/adc-vm.qcow2`).
- Einzelschritte: `adc_agent_env.py remove research qm` (alte adapterConfig: `~/adc-wp1b/run/broker/adapterconfig-<Rolle>.bak.json`); altes Programm `~/adc-wp1b/bin/adc-core.pre-it8-20261123`; alter Agent `~/adc-wp1b/run/broker/adc_ollama_agent.py.pre-it8`; alter Index `~/adc-wp1b/run/brain/index.db.pre-it8`.

## Grenzen
- Budget je Rolle wird weiter nicht durchgesetzt (externe Tiers aus, keine Kostenerfassung).
- Nur `research` und `qm` sind angebunden; weitere Agenten brauchen eigene Wrapper-Konfiguration.
- Der Broker bedient Verbindungen nacheinander (Prototyp); kein Lasttest.
