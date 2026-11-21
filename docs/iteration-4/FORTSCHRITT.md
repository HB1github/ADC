# Fortschritt Iteration 4

Start 2026-11-21, Branch `iteration-4` (von `iteration-3`). Freigabe: Iteration 4 gesamt (1-6), Annahmen siehe BLOCKER.md.

## WP3 Klassifizierung enforce (2026-11-21)
`Router::generate_classified/embed_classified`: Secret im Text -> `blocked_secret` (nie an ein Modell, auch nicht lokal); Python-Agent: Enforce per Default (`ADC_CLASSIFY_ENFORCE=0` schaltet ab): Secret -> Exit 3 `blocked_secret`, keine Klassifizierung moeglich -> Exit 4 `classify_unavailable` (fail-closed), Klassifizierungsfehler -> Restricted; Wrapper schreibt `run_failed` mit `reason`. Tests: Rust (Secret auch bei T0 geblockt), `test_agent_enforce.py` 4/4, E2E in VM (Secret-Input: classify_decision rule_secret, run_failed blocked_secret, keine Ausgabe, verify OK). Kein Cloud-Tier aktiv; Confidential-Tier-Regeln unveraendert (T1+ Deny).
