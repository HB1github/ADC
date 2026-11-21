# Fortschritt Iteration 2

Start 2026-11-21, Branch `iteration-2`. Freigabe: H4 ja, Audit-Anker in Git.

## WP7 Lizenzbewertung (2026-11-21)
- `docs/iteration-2/LIZENZEN.md`: 11 Pakete + MPL/LGPL/EPL einzeln bewertet (nur Lesen in VM `~/paperclip`, kein Netz). Fazit: intern vertretbar, nur `process`-Adapter; Anthropic-/Cursor-/Copilot-/opencode-Adapter aus, nicht weitergeben.
- Offen: opencode-/cursor-Plattformpakete ohne LICENSE, claude-agent-sdk 0.3.328 Herkunft, juristische MPL/LGPL-Bewertung (Hakan/Jurist).

## WP1 Agenten-Audit AK8 (2026-11-21, VM ~/adc-wp1)
`infrastructure/vm/adc_audited_run.py` (+ `test_audited_run.py`, Agent gibt jetzt response_sha256/data_class/tier aus, README) schreibt run_start/model_call/run_end|run_failed in die signierte Kette; kein Rust geaendert.
Tests 3/3 ok (>=3 Eintraege + verify 0, Fehlerlauf, Manipulation -> verify 1); echter qwen3.5:4b-Lauf: 3 Eintraege verify 0; rollback-test snapshot/Lauf/restore -> RESTORE PASS, verify 0 (3 Eintraege).
Offen: Paperclip-Agent-Config (command auf Wrapper umstellen) nicht angepasst; Schluessel in Produktion = H6.
