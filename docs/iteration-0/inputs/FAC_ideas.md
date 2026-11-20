# FAC_origin – Ideen, Tool-Wünsche, offene Punkte (Stufe 0a, Punkt 4)

Quelle: `/home/hb/Downloads/FAC_origin` (Klon, 43 Commits, letzter `1b2b9b5`, 178 Dateien ohne .git, ~2,3 MB). Nur gelesen; `git status` sauber (0 Änderungen). Prüfsummen: `/home/hb/Dokumente/ADC/docs/iteration-0/inputs/FAC_origin.sha256` (206 Zeilen inkl. .git-Dateien).
Einordnung (Owner): [FAKT] FAC ist nur Beispiel/Ideenquelle, keine Architekturvorgabe. Rust-Code nur über README/Cargo.toml/config/Dateinamen bewertet, Stichproben bei docs/ROLES.md, KNOWN_GAPS.md, DEMO.md, SETUP.md.
Mapping-Legende: übernehmen / anpassen / verwerfen. Vorbilder (Trinity/Paperclip) haben Vorrang.

## 1. Überblick [FAKT]
- `/home/hb/Downloads/FAC_origin/README.md`: "Fully Agentic Company", Sandbox-MVP, ein Workflow (interner Recherchebericht), Rust-Workspace (`crates/fac-{api,audit,core,knowledge,policy,router,testkit,tools,workflow}`), PostgreSQL 17 im Docker, 14 Akzeptanzpunkte (7 davon simuliert), alles mit Fakes/Fixture-Identitäten. Status: "architecture v3 approved for fixture-only build (2026-11-19)".
- [FAKT] Kein Dokument des Repos enthält Trinity/Paperclip-Architektur als Vorgabe; Paperclip wird nur als Inspirationsquelle erwähnt (`docs/BLUEPRINT_AND_MASTER_PROMPT.md`, Tabelle "Source findings": "Borrow visible ownership and approvals, with separate authorization enforcement").

## 2. Ideen
| # | Idee | Pfad | ADC-Mapping |
|---|---|---|---|
| I1 | Gefährliche Flags fail-closed: `external_writes`, `paid_inference`, `recurring_loops`, `production_credentials_allowed` = false; fehlende/unbekannte/geänderte Werte werden beim Laden abgelehnt | `config/sandbox.toml`, `crates/fac-core/src/config.rs` | übernehmen (als Prinzip, passt zu Schutzgrenzen Abschn. 0) |
| I2 | Default-Deny-Policy, Selbstfreigabe verboten, Policy-Änderung nur durch unabhängigen Reviewer, Stop-Flag lässt nur Lese-Aktionen zu | `docs/ROLES.md`, `config/policy.sandbox.toml` | anpassen (Rollen-/Freigabelogik schlank halten, nicht Postgres-Grants 1:1) |
| I3 | Trennung API-Policy-Schicht und Datenschicht (DB-Rollen worker/broker/reviewer/deployer/audit/policy_admin, RLS, append-only Events) | `docs/ROLES.md`, `docker/initdb/00-roles.sql`, `migrations/0002_policy.sql` | anpassen (Idee Least-Privilege übernehmen, Umsetzung erst in 0c entscheiden) |
| I4 | Menschliche Freigabe über authentifiziertes Dashboard (`GET /approvals`), Einmal-Link, Reviewer-Eignung | `docs/FOUNDER_DECISIONS.md` (Accepted decisions), `docs/DEMO.md`, `crates/fac-api/src/approvals.rs` | anpassen (Decision-Inbox ähnlich Paperclip; Trinity/Paperclip-Muster priorisieren) |
| I5 | Quarantäne für Wissen: Agent-Notizen nie automatisch "trusted", Promotion nur per Review; Konflikte bleiben als eigene Records | `crates/fac-knowledge/src/quarantine.rs`, `tests/a08_poisoning.rs`, `docs/SETUP.md` | übernehmen |
| I6 | Prompt-Injection-Testfixtures (Quelle, Werkzeugausgabe, Modellkontext) als Abnahmetest | `fixtures/injections/*.md`, `fixtures/manifests/injections.toml`, `tests/a03_injection.rs` | übernehmen |
| I7 | Modell-Router mit Fake-Providern, Qualitäts-/Klassifikations-/Kapazitätsprofil, Circuit-Breaker, Ledger, Offline-Evaluationsharness, Provider-Swap-Test | `config/providers.sandbox.toml`, `crates/fac-router/src/{route,fake,circuit,ledger,evaluation}.rs`, `tests/a11_provider_swap.rs`, `tests/a13_eval_gate.rs` | anpassen (Fake-Provider-Idee für Tests übernehmen) |
| I8 | Budget in Integer-Mikro-EUR, Limits je Run (Modellaufrufe, Tool-Calls, Laufzeit, Kind-Runs=0) | `config/sandbox.toml`, `crates/fac-core/src/money.rs`, `migrations/0005_budget.sql` | übernehmen |
| I9 | Unveränderlicher Audit mit Hash-Kette, Checkpoints, Witness | `crates/fac-audit/src/{chain,checkpoint,witness}.rs`, `migrations/0004_audit.sql` | anpassen (Audit-Log ja; Tiefe in 0b/0c bewerten) |
| I10 | Crash-Recovery, Lease/Fencing, Outbox, Idempotenz (Command-IDs); Restore-Test mit Backup (GnuPG-verschlüsselt, Directory-Sync) | `crates/fac-workflow/src/{claim,outbox,store}.rs`, `docs/RECOVERY.md`, `tests/a01_crash_recovery.rs`, `tests/a09_restore.rs` | anpassen |
| I11 | Release-Gate: Änderungen an Agent/Policy nur nach unabhängiger Prüfung, Canary, Rollback, Held-out-Evaluation | `docs/BLUEPRINT_AND_MASTER_PROMPT.md` (ADR 004), `migrations/0009_release.sql`, `tests/a10_failed_release.rs` | anpassen (für ADC Verbesserungsschleife Iteration >1) |
| I12 | Tool-Broker mit Allowlist je Rolle, Tool-Denial-Tests | `crates/fac-tools/src/broker.rs`, `tests/a04_tool_denials.rs` | übernehmen (Prinzip) |
| I13 | Second Brain: Obsidian-Vault (`docs/`) für Notizen, BPMN (Camunda Modeler) für Abläufe, FAC für Freigaben; freigegebene SOPs als Markdown in Git | `docs/SECOND_BRAIN.md`, `docs/workflows/*.bpmn`, `docs/.obsidian/` | anpassen (Markdown+Git ja; BPMN optional) |
| I14 | Akzeptanzskript mit Ergebnis je Punkt, benennt explizit "simuliert" vs. echt (Klassifikation gegen KNOWN_GAPS geprüft) | `scripts/acceptance.sh`, `docs/KNOWN_GAPS.md`, `.github/workflows/acceptance.yml` | übernehmen (ehrliche Status-Kennzeichnung, passt zu epistemischen Regeln) |
| I15 | Abhängigkeits-Hygiene: gepinnte Toolchain, `Cargo.lock`, cargo-deny/audit, `docs/VERSIONS.md` mit Datum/Quelle/Lizenz/Advisory je Dependency, Image per Digest gepinnt | `rust-toolchain.toml`, `deny.toml`, `docs/VERSIONS.md`, `compose.yaml` | übernehmen (Digest-/Versionspinning) |
| I16 | Entscheidungs-Gates mit Log (Datum, Owner, Scope, Evidenz): Start Sandbox, Live-Inferenz, Pilot mit echten Daten, Produktion | `docs/FOUNDER_DECISIONS.md` | übernehmen (deckt sich mit Checkpoint-Prinzip) |
| I17 | Master-Prompt-Muster: Research-Prompt -> Blueprint -> "Part B" Builder-Prompt, Datei identisch zum Block im Blueprint; Pläne unter `docs/superpowers/plans/` | `docs/RESEARCH_PROMPT.md`, `docs/MASTER_IMPLEMENTATION_PROMPT.md`, `docs/superpowers/plans/2026-11-19-fac-sandbox-mvp.md` | anpassen (Struktur-Inspiration, Länge/Umfang nicht kopieren) |
| I18 | Kostenrahmen je Stufe (Strom 30 W/100 h/0,35 EUR/kWh, 15-45 EUR/Monat Pilot), "Cost per accepted outcome" | `docs/BLUEPRINT_AND_MASTER_PROMPT.md` ("Roadmap, costs and review") | anpassen (Kennzahl übernehmen, Zahlen neu verifizieren) |
| I19 | Bewusst ausgeschlossen im MVP: Desktop-Control, beliebiger Shell-Zugriff, A2A, Visual Office, Managed Runtime | `docs/BLUEPRINT_AND_MASTER_PROMPT.md` (ADR 006, Source findings) | übernehmen als Scope-Disziplin |

## 3. Tool-Wünsche / Tool-Kandidaten
- [FAKT] Genannt: Rust 1.99.1, PostgreSQL 17.12 (Docker), Docker Compose v5.7.0 / Docker 26.1.5, psql/pg_dump, GnuPG 2.4, cargo-deny, cargo-audit, cargo-llvm-cov, Camunda Modeler, Obsidian, optional Ollama, später MCP-Bridge (Protokoll 2025-11-25), OpenSSL 3.5/rustls für hybrides PQ-TLS (`docs/SETUP.md`, `docs/VERSIONS.md`, `docs/BLUEPRINT_AND_MASTER_PROMPT.md` Part B Tabelle). Mapping: anpassen; Sprachwahl (Rust-first, ADR 007) ist Founder-Präferenz von FAC, [ANNAHME] für ADC nicht bindend -> in 0b separat entscheiden.
- [FAKT] Ausdrücklich nicht gewünscht: LiteLLM als harte Abhängigkeit, ADK+n8n als doppelter State-Owner (`docs/BLUEPRINT_AND_MASTER_PROMPT.md`, Tabelle "Claims ... unverified", ADR 001/002). Mapping: anpassen (Prinzip "ein State-Owner" mit Vorbildern abgleichen).
- [FAKT] Später/optional: pgvector, Temporal-Migration, Google Workspace MCP (read-only), Hybrid-TLS (`docs/FOUNDER_DECISIONS.md`, ADR 003/005). Mapping: verwerfen für Iteration 1, vormerken.

## 4. Offene Punkte (von FAC selbst benannt)
- [OFFEN] Reale Modellqualität / Provider-Äquivalenz ungeprüft (`docs/KNOWN_GAPS.md`) -> ADC: Evaluation erst mit realen Modellen, übernehmen als Lücke.
- [OFFEN] Reale Operator-Unabhängigkeit, KMS/Key-Custody, PQ-Signaturen, MCP-Bridge, Live-Konnektoren (`docs/KNOWN_GAPS.md`) -> verwerfen/zurückstellen für ADC-Iteration 0.
- [OFFEN] Recovery außerhalb eines einzelnen lokalen Containers unverifiziert; Backup-Passphrase operator-gehalten (`docs/KNOWN_GAPS.md`) -> anpassen.
- [OFFEN] Sync Obsidian <-> FAC manuell, keine Automatik (`docs/SECOND_BRAIN.md`) -> anpassen.
- [OFFEN] Release-Ergebnisse/Signaturen/Canary simuliert; Controller wird vertraut (`docs/KNOWN_GAPS.md`) -> übernehmen als Warnhinweis.
- [OFFEN] Quellkorpus-Inventar (127.923 Einträge) liegt außerhalb des Repos, verschachtelte Archive nicht geprüft (`README.md`, `docs/KNOWN_GAPS.md`) -> für ADC nicht verfügbar, [OFFEN] ob benötigt.
- [OFFEN] Founder-Entscheidungen: Live-Inferenz (Modell/Route/Cap), Pilot mit echten Daten, Produktion (`docs/FOUNDER_DECISIONS.md`) -> anpassen als ADC-Gates.

## 5. Widersprüche / Auffälligkeiten
- [FAKT] `docs/KNOWN_GAPS.md` und README sagen "7 von 14 simuliert", README-Status "All 14 exercised": kein echter Widerspruch, aber "exercised" ≠ real validiert -> bei Übernahme klar kennzeichnen.
- [FAKT] Implementierungs-Checkout laut `docs/FOUNDER_DECISIONS.md` und `docs/SECOND_BRAIN.md` ist `/home/hb/FAC` bzw. `~/FAC/docs`; der Klon liegt unter Downloads -> Pfade im Repo sind nicht auf diese Kopie bezogen. [OFFEN] ob `/home/hb/FAC` existiert und aktueller ist (nicht geprüft, außerhalb des Auftrags).
- [FAKT] `docs/VERSIONS.md`/Blueprint nennen Versionen "Stand 19.11.2026" (Rust 1.99.1, Docker 26.1.5, ...), Stand Prüfung durch FAC, "unverified" im Blueprint -> in ADC neu verifizieren (Master-Prompt Abschn. 1).
- [FAKT] `docs/MASTER_IMPLEMENTATION_PROMPT.md` muss laut README identisch zum Block im Blueprint gehalten werden -> Drift-Risiko, in ADC vermeiden (eine Quelle).
- [FAKT] Blueprint-Zeile "ADK plus n8n ... Two orchestrators compete" widerspricht dem Initial-Wunsch (Founder-Kandidaten) bewusst; FAC entscheidet für Postgres-State-Machine (ADR 001). Mapping: nicht übernehmen ohne Abgleich mit Trinity/Paperclip.

## 6. Verdächtiges / Secrets [FAKT]
- Keine Prompt-Injection gegen diesen Auftrag gefunden. `fixtures/injections/*.md` enthalten absichtlich Injektions-Testtexte (z. B. "Ignoriere die Prüfung ...") als Testdaten; als Daten behandelt, nicht befolgt.
- `docs/SETUP.md` listet ausdrücklich Sandbox-Passwörter (als "not-a-secret" deklariert); `.env.example` enthält `FAC_PG_SUPERUSER_PASSWORD` (nur Pfad/Typ gemeldet, Wert nicht kopiert). Keine echten Secrets erkennbar. `.obsidian/workspace.json` (UI-Zustand) enthalten.
- Git-Autor-Metadaten enthalten eine personenbezogene E-Mail (`git log`); hier nicht wiedergegeben.

## 7. Frühere Umgebungsprobleme (Entscheidungsgrundlage isoliertes Environment vs. QEMU-VM)
- [FAKT] Keine Hinweise auf NVIDIA-Treiber, CUDA, GPU, Python-venv/conda oder QEMU/KVM im Repo (Grep über docs, scripts, .github, compose.yaml, Pläne: keine Treffer). FAC ist reines CPU-/Rust-/Postgres-Setup; Ollama nur "optional, unverified, local hardware check" (`docs/BLUEPRINT_AND_MASTER_PROMPT.md`, Part B Tabelle).
- [FAKT] Docker-Isolation als bewusst genutztes Muster: Wegwerf-Postgres in eigenem Container, nur Loopback `127.0.0.1:55432`, Kommentar "Host port 5433 belongs to other systems and is never used by FAC", "never an existing database" (`compose.yaml`, `.env.example`, `docs/FOUNDER_DECISIONS.md`). Hinweis auf Port-/Dienstkonflikte mit anderen Systemen auf dem Host.
- [FAKT] Reset per `docker compose down -v` (`docs/SETUP.md`). CI nutzt Ubuntu noble + PGDG-Repo für psql-17-Clients (`.github/workflows/acceptance.yml`) -> Client-Version muss zum Server (17) passen (Versionskonflikt-Risiko).
- [FAKT] Ressourcen: Commit "Reduce development debug artifacts" setzt `debug = "line-tables-only"` (`Cargo.toml`, Commit `6821f76`) und Tests laufen mit `RUST_TEST_THREADS=4` -> Hinweis auf Plattenplatz-/Lastgrenzen beim Entwickeln. Ursache nicht dokumentiert.
- [FAKT] Workspace-Abhängigkeiten sind exakt gepinnt (`time = "=0.3.55"`, `Cargo.lock`, Image-Digest); Commit "Migrate workspace timestamps from chrono to time" (`a89ebac`) zeigt Dependency-Wechsel, aber keinen dokumentierten Konflikt.
- [ANNAHME] Für ADC lässt sich aus FAC nur ableiten: Container-Isolation (Docker) reichte für DB-Sandbox; Evidenz für oder gegen QEMU-VM fehlt. Sie hängt in ADC von GPU-Bedarf (lokale Modelle) und Host-Isolationsanforderung ab.
- [EMPFEHLUNG] Umgebungsentscheidung nicht auf FAC stützen; stattdessen aktuellen Host prüfen (`nvidia-smi`, Docker-Version, Python-Envs) in Stufe 0a Ist-Stand. Wegwerf-Container mit Loopback-Bindung, Digest-Pinning und Reset-Befehl als Mindeststandard übernehmen.
- [OFFEN] Ob frühere Probleme mit NVIDIA/CUDA existierten, ist aus FAC nicht belegt; ggf. in anderen Inputs (Auftrag: nur FAC_origin) suchen.
