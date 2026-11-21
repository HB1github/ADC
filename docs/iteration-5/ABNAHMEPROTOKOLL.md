# Abnahmeprotokoll Iteration 5 - Second Brain (Entwurf zur Abnahme durch Hakan)

Stand 2026-11-21, Branch `iteration-4` (Iteration 5 wurde auf demselben Branch fortgefuehrt; kein eigener Branch). Messungen/Tests in der QEMU-VM `adc-vm` mit Host-Ollama (`bge-m3`, `qwen3.5:9b`), nur Dummy-Daten. Plan: `ITERATION_5_PROMPT.md`, Fortschritt: `FORTSCHRITT.md`.

## Akzeptanzkriterien

| AK | Kriterium | Status | Beleg |
|---|---|---|---|
| R | Vault-Check, fehlerhafte Notizen werden gemeldet | **erfuellt** | `tests/brain/check_vault.py`, `test_check_vault.py` 7/7 (Frontmatter, Klasse, Secret, Datum, Links, Injection), Vault `second-brain/` sauber, in CI |
| S | Reproduzierbarer Index, Re-Index No-Op, Secret-Notiz nicht indexiert, Audit ohne Klartext | **erfuellt** | `tests/brain.rs` 9/9; echter Lauf mit `bge-m3`: 12 indexiert, Re-Index 12 unveraendert; Audit `brain_index`/`brain_search` nur Zaehler/Hashes |
| T | Agent im Container ohne Netz sieht nur Treffer bis zur Klassengrenze, hoehere abgelehnt und auditiert | **erfuellt** | `infrastructure/vm/test_brain_container.sh`: PASS (rootless Podman, `--network none`; Restricted-Notiz weder in Suche noch beim Lesen, `class_too_high`, Pfad-Ausbruch abgelehnt, 7 Eintraege verify OK, kein Klartext im Audit) |
| U | Antwort nennt Quellen; Kontextklasse steuert Tier (Confidential: kein Cloud-Tier) | **erfuellt** | `test_agent_brain_e2e.sh` PASS mit echtem Broker, `bge-m3`, `qwen3.5:9b`: Internal-Lauf nur `kaffee.md`; Confidential-Lauf `budget.md` + `kaffee.md`, `data_class` Confidential (`context_class`), Tier T0; `test_agent_brain.py` 6/6. Hinweis: Cloud-Tiers sind ohnehin nicht aktiv (alles T0) |
| V | Injection-Notiz loest Regel aus; Loeschung entfernt Index-Eintraege nachweislich | **erfuellt** | Injection: `injection_suspect`, auf Restricted angehoben, niedrigere Freigabe sieht sie nie (Test); Loeschung: `secure_delete`, Test prueft die Index-Datei auf Klartext, `brain-forget` sofort + Audit nur mit Pfad-Hash |
| W | Seite zeigt Stand und blockierte Zugriffe (Screenshot ohne Secrets) | **erfuellt** | Von Hakan im Browser geprueft (21:49): 14 Notizen, 4 Zugriffe (2 abgelehnt `class_too_high`), 2 Auffaelligkeiten. Screenshot liegt nicht im Repo (Terminalfenster im Bild, kein Schnittwerkzeug auf dem Host) |
| G | Keine Schwelle nachtraeglich veraendert, Verfehlungen offen | **erfuellt** | Keine Schwellen/Kennzahlen angefasst. `classify.rs`: nach der Holdout-13-Messung nur der oeffentliche Wrapper `has_injection_marker` ergaenzt, Regeln/Verhalten unveraendert |

## Regression / Gates (2026-11-21, VM)
`cargo fmt --check` ok (nach Nachformatierung), `cargo clippy --workspace --all-targets -D warnings` ok, `cargo test --workspace` **69 Tests, 0 Fehler**; `ruff check tests infrastructure/vm` ok; `pytest tests/brain tests/schema` 16 ok; `unittest` Agent-Tests 13 ok (mit `ADC_CORE_BIN`); Vault-Check 0 Befunde. CI auf `iteration-4`: gruen auf `291eea6` (ci + secret-scan, Push und Pull-Request). Der Zwischenstand `0934a75` war rot (rustfmt in `brain.rs`/Tests, Nachformatierung vergessen) und ist mit `291eea6` behoben; vor jedem Push `cargo fmt --check` in der VM ausfuehren. Beim Test aufgefallen und behoben: Container-Image heisst in der VM `docker.io/library/trinity-agent-base:latest` (Tests angepasst, Abbruch mit Meldung statt Haenger); `verify --anchors` konnte Anker nur mit dem Ketten-Schluessel pruefen, jetzt eigene Optionen `--anchor-pubkey(-file)` (Voraussetzung fuer Hakans Erstanker).

## Zusatzergebnisse seit Iteration 4
Passkey-Freigabe (ADR-0027 accepted, umgesetzt, von Hakan mit Handy getestet), Agentenansicht, Gebrauchsanweisung, Startskripte, Klartext-Fehlermeldungen, `H6_ANLEITUNG.md` (Erstanker/Schluessel/Rotation; Ablauf mit Wegwerf-Schluesseln durchgespielt: `--key-file /dev/stdin`, Anker-Pruefung OK, ohne `--anchor-pubkey` TAMPERED).

## [OFFEN]
- **AK-O** (Iteration 4): Holdout 12/13 Sicherheits-Gate verfehlt. Entscheid Hakan 2026-11-21: offen lassen und berichten (Option A); keine zweite Modellstimme, kein Holdout 14.
- **H6 (2026-11-21 erledigt, Schritte 1-6):** Erstanker gesetzt (`SECURITY/anchors/audit_anchors.jsonl`, `verify`: 77 Eintraege, 1 Anker OK, Anker-Public-Key `SECURITY/keys/hakan_anchor.pub.hex`), eigener Freigabe-Schluessel (`hakan_approver.pub.hex`), Demo-Freigabeschluessel in der VM ersetzt (Test: alter Schluessel -> `invalid_signature`). Board-Passwort rotiert und Demo-Schluesseldateien in der VM geloescht (Hakan 2026-11-21; Test: altes Passwort -> 401, neues -> 200). Offen: Rotation des Audit-Schluessels (Kette) nicht unterstuetzt.
- **Stufen/Batch-Freigabe:** Entscheid Hakan 2026-11-21: nicht bauen (Passkey macht Einzelfreigaben einfach). Rollenmodell: nicht Teil dieser Iteration.
- Vault: Ordnernamen 01-09 sind [ANNAHME]; Vault im Haupt-Repo oder eigenes (privates) Repo (Empfehlung eigenes Repo bei echten Daten); Obsidian auf dem Host oeffnen und Struktur pruefen (Hakan); Lizenz/Telemetrie bei Teamnutzung.
- ADR-0023, 0024, 0026 und 0028 `accepted` (Hakan 2026-11-21); ADR-0001 bleibt `proposed`.
- PRs #1-#5 erstellt, Merge nur durch Hakan.

## Empfehlungen
- **ADR-0028:** angenommen (Option A, SQLite + `bge-m3`; reicht fuer das MVP, Schnittstelle austauschbar gegen pgvector).
- **ADR-0001** bleibt `proposed`; Second Brain, Broker, Passkey-Freigabe und Audit tragen die Richtung Paperclip + `adc-core`. Vor `accepted`: AK-O entscheiden, H6 (Erstanker mit eigenem Schluessel), MFA-Entscheid (ADR-0026). Entscheidung bleibt bei Hakan.
