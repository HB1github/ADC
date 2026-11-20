# Fortschritt Iteration 1 (Zwischenstand WP1-WP3)

Stand 2026-11-20. Alle Befehle in der QEMU-VM (`~/adc-build`, Rust 1.100.0 via rustup im Home von `deb`). Nichts committet.

| WP | Befehl | Ergebnis |
|---|---|---|
| WP1 | `cargo fmt --check` | ok |
| WP1 | `cargo clippy --workspace -- -D warnings` (auch `--all-targets`) | ok |
| WP1 | `cargo deny check` | advisories/bans/licenses/sources ok (nur Warnungen "license-not-encountered") |
| WP1 | `cargo audit` | exit 0, 55 Crates, keine Vulnerabilities (advisory-db 1555 Eintraege) |
| WP1 | `gitleaks dir` / `gitleaks git` (v8.30.1, Checksumme geprueft, `--redact`) | no leaks (Arbeitsbaum; 2 Commits) |
| WP1 | Grep nach Key-/Token-Mustern | keine Treffer |
| WP2 | `python3 -I -m unittest discover -s tests/schema -p "test_*.py"` | 9 Tests ok; Metavalidierung (Draft 2020-12) der 3 Schemas ok; Agent >=12, Role 8, Policy 10 negative Faelle + semantische Negativfaelle |
| WP3 | `cargo test --workspace` | 9 Tests ok (`tests/audit_tamper.rs`: intakt, leer, Trigger, Payload-Manipulation, Hash-Neuberechnung ohne Key, geloeschte Zeile, fremder Key, CLI Exit 0/1/2) |

AK1 und AK2 belegt (siehe Tests). Krypto-Crates/Auditstatus: `SECURITY/crypto-notes.md`. Offen: `pip-audit`/`ruff` (kein Python-Paket in WP1-3), CODEOWNERS-Pruefung, `cargo deny` im CI nur als Geruest (GitHub-Action nicht ausgefuehrt).
