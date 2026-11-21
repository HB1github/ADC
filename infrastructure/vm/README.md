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
