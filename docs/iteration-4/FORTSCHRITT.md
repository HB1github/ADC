# Fortschritt Iteration 4

Start 2026-11-21, Branch `iteration-4` (von `iteration-3`). Freigabe: Iteration 4 gesamt (1-6), Annahmen siehe BLOCKER.md.

## WP3 Klassifizierung enforce (2026-11-21)
`Router::generate_classified/embed_classified`: Secret im Text -> `blocked_secret` (nie an ein Modell, auch nicht lokal); Python-Agent: Enforce per Default (`ADC_CLASSIFY_ENFORCE=0` schaltet ab): Secret -> Exit 3 `blocked_secret`, keine Klassifizierung moeglich -> Exit 4 `classify_unavailable` (fail-closed), Klassifizierungsfehler -> Restricted; Wrapper schreibt `run_failed` mit `reason`. Tests: Rust (Secret auch bei T0 geblockt), `test_agent_enforce.py` 4/4, E2E in VM (Secret-Input: classify_decision rule_secret, run_failed blocked_secret, keine Ausgabe, verify OK). Kein Cloud-Tier aktiv; Confidential-Tier-Regeln unveraendert (T1+ Deny).

## WP5 Credential-Broker Prototyp (2026-11-21)
`adc-core broker` (Unix-Socket 0600, `src/broker.rs`): Tool-/Pfad-Allowlist, Datenklassen-Grenze je Tool, Credentials nur im Broker (Store ausserhalb des Repos), nur GET gegen konfigurierte Hosts, Antwortfilter (Credential und Secret-aehnliche Inhalte -> `[REDACTED]`), Audit `broker_call` nur mit Hashes (Pfad/Antwort). Rust-Test `tests/broker.rs` (Allowlist, Filter, Mock sieht Credential, abgelehnte Aufrufe erreichen den Dienst nicht, Audit ohne Klartext, verify OK). Container-Test `infrastructure/vm/test_broker_container.sh` (rootless Podman, `--network none`, `--read-only`, cap-drop ALL, Socket als einziger Kanal): PASS - Credential im Container weder in Antwort noch in env, Pfad-/Tool-Verstoesse abgelehnt, Container ohne Netz, 3 Eintraege verify OK. Grenzen: Prototyp, nur Mock-Dienst, sequentiell, kein Rate-Limit/TLS, Socket-Zugriff per Besitzer-uid (`--userns=keep-id`).
