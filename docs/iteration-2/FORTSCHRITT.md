# Fortschritt Iteration 2

Start 2026-11-21, Branch `iteration-2`. Freigabe: H4 ja, Audit-Anker in Git.

## WP7 Lizenzbewertung (2026-11-21)
- `docs/iteration-2/LIZENZEN.md`: 11 Pakete + MPL/LGPL/EPL einzeln bewertet (nur Lesen in VM `~/paperclip`, kein Netz). Fazit: intern vertretbar, nur `process`-Adapter; Anthropic-/Cursor-/Copilot-/opencode-Adapter aus, nicht weitergeben.
- Offen: opencode-/cursor-Plattformpakete ohne LICENSE, claude-agent-sdk 0.3.328 Herkunft, juristische MPL/LGPL-Bewertung (Hakan/Jurist).

## WP1 Agenten-Audit AK8 (2026-11-21, VM ~/adc-wp1)
`infrastructure/vm/adc_audited_run.py` (+ `test_audited_run.py`, Agent gibt jetzt response_sha256/data_class/tier aus, README) schreibt run_start/model_call/run_end|run_failed in die signierte Kette; kein Rust geaendert.
Tests 3/3 ok (>=3 Eintraege + verify 0, Fehlerlauf, Manipulation -> verify 1); echter qwen3.5:4b-Lauf: 3 Eintraege verify 0; rollback-test snapshot/Lauf/restore -> RESTORE PASS, verify 0 (3 Eintraege).
Offen: Paperclip-Agent-Config (command auf Wrapper umstellen) nicht angepasst; Schluessel in Produktion = H6.

## WP2 Audit-Anker AK-B (2026-11-21, VM ~/adc-wp2)
Neu `audit/anchor.rs`, Subcommand `adc-core anchor` und `verify --anchors` (signierter Checkpoint n/Kopf-Hash/ts, Praefix adc-anchor-v1, JSON-Lines in SECURITY/anchors/); Tests `tests/audit_anchor.rs` 8/8; Doku crypto-notes.md + SECURITY/anchors/README.md.
Gates: fmt (eigene Dateien), clippy -D warnings, cargo test --workspace gruen, cargo deny ok. Offen: Einchecken der Anker-Datei/Erstanker durch Hakan-Key (HITL); lokale Kuerzung der Anker-Datei nur via Git-Historie erkennbar.

## WP4 Tooling-Gates AK-D (2026-11-21, VM ~/adc-wp4)
ruff/pytest/pip-audit/gitleaks/mmdc/cargo-Gates real ausgefuehrt, Ergebnisse in TOOLING_GATES.md; gitleaks 13 Commits sauber, cargo fmt/clippy/test(37)/deny/audit gruen, pytest 16 ok, Lintfixes in 7 Python-Dateien (27 auf 9 Funde).
Offen: pip-audit nur auf Host (VM ohne Netz-Erlaubnis/ensurepip), EXE001/SIM115/BLE001 unveraendert; VM-Egress ist netzseitig offen (Befund an Hakan).
