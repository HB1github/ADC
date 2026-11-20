# Fortschritt Iteration 1 (Zwischenstand WP1-WP3, WP5)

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

## WP5 Ollama-Routing (2026-11-20, VM, nichts committet)

| WP | Befehl | Ergebnis |
|---|---|---|
| WP5 | `cargo test --workspace` | 18 Tests ok (9 audit, 8 `tests/router_confidential.rs`, 1 live ignoriert) |
| WP5 | `cargo test --test router_confidential -- --ignored --nocapture` (VM -> `http://10.0.2.2:11434`) | `qwen3.5:4b` generate -> "Hallo!"; `bge-m3` embed -> 1024 Dim.; Audit-Kette (4 Eintraege) verifiziert; Dummy-Prompt, keine Realdaten |
| WP5 | `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings` | ok |
| WP5 | `cargo deny check` / `cargo audit` | advisories/bans/licenses/sources ok / exit 0 (62 Crates) |
| WP5 | `gitleaks dir` (v8.30.1, `--redact`) | no leaks. Hinweis: ein Sync kopierte versehentlich `.env` in `~/adc-build` (VM, Fund dort); VM-Kopie per `shred -u` entfernt, danach sauber. Host-`.env` unveraendert, nie gelesen |

Umfang: `services/adc-core/src/router/{mod.rs,classes.rs,client.rs}`. Neue Abhaengigkeit: `serde_json` (MIT/Apache, JSON-Bau/-Parse; HTTP-Client bewusst ueber `std::net::TcpStream`, HTTP/1.0, nur `http://`, nur `/api/generate` + `/api/embed`, kein reqwest/TLS-Stack). Hinter Trait `LlmClient` (Mock in Tests).

Verhalten: Datenklasse x Tier wie `policy.example.yaml` (T0 fuer alle Klassen; T1 nur Public und nur mit HITL, sonst deny; T2 deny). Tier 1/2 im MVP hart inaktiv (`tier_inactive_mvp`). Fehlende/unbekannte Klasse = Blockade; deklarierte Klasse unter Mindestklasse (`floor_class`) = hoehere gilt. Endpoint-Allowlist exakt `http://10.0.2.2:11434`. Modelle nur `qwen3.5:9b` (Default), `qwen3.5:4b` (Fast), `bge-m3` (Embed). Audit (Ed25519, bestehende Kette): `route_decision` je Entscheidung (auch deny), `model_call` je Aufruf (Prompt nur als SHA-256 + Laenge); Audit-Fehler = kein Aufruf.

AK5 belegt: `confidential_never_reaches_tier1_or_tier2`, `misclassification_floor_wins`, `unknown_or_missing_class_is_blocked`, `external_tiers_inactive_in_mvp`, `endpoint_outside_allowlist_is_blocked_and_audited`. AK8 fuer Routing belegt: `every_decision_and_call_is_audited_and_signed`.

Offen/Annahmen: Restricted/Secret auf T0 werden vom Router erlaubt; das HITL-Gate H1 laut Policy (`Restricted read`) ist nicht im Router, sondern Aufgabe des PDP/WP4. Policy ist im Router als Tabelle gespiegelt (kein YAML-Parser, keine Zusatz-Dependency); Laden aus YAML spaeter. Tests wurden zusammen mit der Implementierung geschrieben, nicht strikt Red-Green.
