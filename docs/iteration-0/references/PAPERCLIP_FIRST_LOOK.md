# Paperclip – Erstanalyse (Stufe 0a)

Abrufdatum: 2026-11-20. Klon: `/home/hb/Dokumente/ADC_refs/paperclip` (`--depth=50`, HEAD `2898acee`, 2026-11-20). Pfade relativ zum Klon. Nur Lesen; nichts installiert/gestartet. `gh` fehlt, GitHub-API per unauthentifiziertem `curl`. Doku-Webseite paperclip.ing/docs nicht separat abgerufen ([OFFEN]); stattdessen `docs/` im Repo.
Prompt-Injection: im gelesenen Material keine Anweisungen an Agenten mit Wirkung auf diese Analyse bemerkt ([FAKT]). AGENTS.md richtet sich an Repo-Contributors und wurde nur als Daten gelesen.

## 1. Eckdaten
- [FAKT][VERALTET-RISIKO] 115.441 Sterne, 19.163 Forks, 6.961 offene Issues+PRs, erstellt 2026-03-02, letzter Push 2026-11-20 (`curl api.github.com/repos/paperclipai/paperclip`).
- [FAKT] Letzte Releases: v2026.1117.0 (2026-11-18), v2026.1106.0, v2026.1023.0 (Kalenderversionierung, ~2-3 Wochen Takt) (API `/releases`).
- [FAKT] Klon enthält nur 50 Commits (Shallow); Gesamtzahl nicht erhoben. Commits vom 2026-11-20 mehrfach täglich -> sehr aktive Entwicklung.
- [FAKT] Lizenz MIT, (c) 2025 Paperclip AI (`LICENSE`; API spdx MIT). Keine Enterprise-/Open-Core-Grenze im Root gefunden ([OFFEN]: Plugins/Subpakete einzeln nicht geprüft; `docker/tailscale.LICENSE` ist separate Fremdlizenz für Tailscale-Binaries).
- [ANNAHME] Sehr hohe Sterne-/Issue-Zahl bei 8 Monaten Alter = starker Hype, hohe Änderungsrate -> hoher Pflegeaufwand bei Fork, Breaking-Change-Risiko.

## 2. Komponenten
- [FAKT] Monorepo pnpm-Workspace + turbo: `server/` (Express REST + Orchestrierung), `ui/` (React+Vite Board-UI), `cli/` (`paperclipai`), `packages/{db,shared,adapters,adapter-utils,plugins,mcp-server,skills-catalog,teams-catalog,paperclip-runner,tailscale-https-broker,paperclip-eval-kernel}`, `skills/`, `rules/`, `evals/` (`AGENTS.md` §3, `pnpm-workspace.yaml`).
- [FAKT] Adapter: claude-local, codex-local, cursor-local/-cloud, gemini-local, grok-local, kimi-local, opencode-local, pi-local, hermes, hermes-gateway, openclaw-gateway; Docs auch `http`, `process` (`packages/adapters/`, `docs/adapters/`).
- [FAKT] Sandbox-Provider-Plugins: boxd, cloudflare, createos, daytona, e2b, exe-dev, kubernetes, modal, novita (`packages/plugins/sandbox-providers/`).
- [FAKT] Chat-Kanäle (Slack, Discord, Telegram, Teams, GitHub, Voice) im Schema/Patches (`packages/db/src/schema/chat_*.ts`, `pnpm-workspace.yaml` patches).
- [FAKT] Auth: Better Auth (`docs/deploy/deployment-modes.md`). DB: PostgreSQL via Drizzle, 198 Schema-Dateien (`packages/db/src/schema`).
- [FAKT] Secrets-Verwaltung, Storage, AWS-ECS, Tailscale-Doku vorhanden (`docs/deploy/*.md`; `company_secrets*.ts`).

## 3. Datenmodell (ADC-Begriffe)
- **Agent** [FAKT]: Tabelle `agents`: `companyId`, `name`, `role` (Freitext, Default "general"), `title`, `reportsTo` (Selbstreferenz = Org-Hierarchie), `adapterType/adapterConfig/runtimeConfig`, `defaultEnvironmentId`, `budgetMonthlyCents/spentMonthlyCents`, `status/pausedAt/pauseReason`, `permissions` (jsonb), Lifecycle-Felder (`packages/db/src/schema/agents.ts`). Dazu `agent_api_keys`, `agent_identity_keys`, `agent_config_revisions`, `agent_instruction_revisions`, `agent_memberships`.
- **Rolle** [FAKT]: nur Freitext `role` + `permissions` jsonb + `principal_permission_grants`, `instance_user_roles`, `company_memberships`. Kein eigenes Rollen-Katalog-Schema bei Agenten gefunden ([OFFEN]: Details in `doc/agent-permission-defaults.md` nicht gelesen).
- **Abteilung/Org** [FAKT]: Org = `companies` (Multi-Company) + `reportsTo`-Baum. Keine Tabelle `departments` gefunden (Dateiliste-Grep). [ANNAHME] Abteilungen nur über Teams-Katalog (`packages/teams-catalog`, `agent_memberships`) oder Projekte abbildbar.
- **Skill** [FAKT]: `company_skills`, `company_skill_sources`, `company_skill_policies`; App-Katalog `packages/skills-catalog`; Laufzeit-Skills `skills/`; Skills-Injection in Claude-Adapter (`docs/adapters/claude-local.md`).
- **Gate/Governance** [FAKT]: `approvals` (type, status pending/..., payload, `decidedByUserId`, decisionNote), `approval_comments`, `issue_approvals`; Execution-Policy je Issue mit Stufen `review`/`approval`, vom Runtime erzwungen (`docs/guides/execution-policy.md`, `schema/approvals.ts`). Hiring neuer Agenten mit Board-Freigabe laut README/Master-Prompt ([FAKT] README Z.149 „approve hires“). Weitere: `decisions`, `decision_queues`, `completion_contracts`, `automatic_run_brakes`, `issue_tree_holds`.
- **Budget** [FAKT]: `budget_policies`, `budget_incidents`, `cost_events`, Agent-/Projekt-/Company-Budgets, Pause bei Limit (README Z.135, Schema).
- **Audit** [FAKT]: `activity_log` (actorType/actorId, action, entity, agentId, runId, responsibleUserId, details jsonb) (`schema/activity_log.ts`). Keine Hash-Kette/Signatur im Schema (Grep hash|chain|signature|append: kein Treffer) -> [FAKT] nicht manipulationsgeschützt/append-only erzwungen; [OFFEN] ob DB-seitig Update/Delete gesperrt.
- **Aufgaben** [FAKT]: `goals`, `projects`, `issues` (+ Relations, Dokumente, Labels, Comments), `routines`, `heartbeat_runs`, `agent_wakeup_requests` (Heartbeat-Scheduling).

## 4. Deployment & Systemvoraussetzungen (Env vs. QEMU-VM)
- [FAKT] Node `>=24.11.0`, pnpm `9.15.4` (`package.json` engines/packageManager). Dockerfile-Basis `node:24-trixie-slim` (`Dockerfile`). Debian 13 (trixie) hat laut Basisimage Node-24-Pfad; Host-Node-Version nicht geprüft ([OFFEN]).
- [FAKT] PostgreSQL: Default eingebettet (`embedded-postgres@18.1.0-beta.16`, gepatcht, lädt Binaries); extern per `DATABASE_URL` (Compose nutzt `postgres:17-alpine`; Supabase dokumentiert) (`docs/deploy/database.md`, `docker/docker-compose.yml`). Ein Serverprozess kann bis ~73 DB-Verbindungen öffnen.
- [FAKT] Docker nicht zwingend: lokal `pnpm dev`/`npx paperclipai onboard`; Docker-Quickstart optional (`docs/deploy/docker.md`, `AGENTS.md` §4). Docker/Podman ist laut Koordinator auf dem Host nicht vorhanden -> nativer Betrieb möglich, Container-Isolation der Agenten nur über Sandbox-Provider/Remote.
- [FAKT] Ports: 3100 (API+UI), Dev-UI 5173 (Review-Image), Postgres 5432 (`docs/deploy/docker.md`, `docker/*.yml`).
- [FAKT] Native Module: `sharp`, `ssh2`, `embedded-postgres` (plattformspezifische Binaries), `esbuild` (`server/package.json`). Build-Toolchain-Bedarf [OFFEN] (nicht ausgeführt).
- [FAKT] Kein GPU/CUDA-Bedarf in Docs/README (Grep cuda|gpu: kein Treffer). Modelle laufen extern/CLI-seitig; lokale LLMs/Ollama nicht Kern [OFFEN].
- [FAKT] Zusätzlich benötigt: installierte Agent-CLIs (`claude`, `codex` ...) + API-Key/OAuth/Subscription-Login (`docs/adapters/claude-local.md`). Docker-Image bündelt git, gh, ripgrep, python3 (`Dockerfile`).
- [FAKT] Modi: `local_trusted` (Default, nur Loopback, kein Login) vs `authenticated` private/public (Better Auth; public braucht Reverse-Proxy/öffentliche URL) (`docs/deploy/deployment-modes.md`).
- [EMPFEHLUNG] Wegen Host-Ausführung von Agenten (s. 5) und fehlendem Docker: Paperclip nur in der QEMU-VM betreiben (Node 24, pnpm, embedded oder VM-lokales Postgres), Host unberührt; Zugriff nur über Loopback/Tailscale-ähnlich, `local_trusted` nie netzwerkexponiert.

## 5. Agenten-Ausführung & Sicherheitsmodell
- [FAKT] `claude_local`: startet Claude-Code-CLI als Kindprozess in konfigurierbarem `cwd`; `dangerouslySkipPermissions` Default **true** (headless) (`docs/adapters/claude-local.md`). Codex-Adapter setzt analog Approval-Bypass selbst (`packages/adapters/codex-local/src/server/execute.ts` ~Z.155 Kommentar).
- [FAKT] Ohne Sandbox-Environment laufen Agenten somit mit den Rechten des Paperclip-Serverprozess-Users (Host-Dateisystem, Env, ~/.claude/~/.codex-Logins). [ANNAHME] aus Code-/Doc-Lage abgeleitet, nicht praktisch getestet. Optional: Environments/Sandbox-Provider (Remote: Daytona, E2B, Kubernetes ...) und `local-process-sandbox` in adapter-utils (Umfang [OFFEN]).
- [FAKT] Docker-Image läuft als `node`-User via gosu/tini; `docker/untrusted-review` mit `cap_drop: ALL`, `no-new-privileges`, tmpfs (nur für PR-Review-Zweck) (`Dockerfile`, `docker/docker-compose.untrusted-review.yml`).
- [FAKT] Auth: Better Auth; Board-/Agent-API-Keys, Principal-Permission-Grants, Company-Scoping (`assertCompanyAccess`).
- [FAKT] Secrets: eigener Store mit Versionen/Bindings/Provider-Configs, `env` unterstützt Secret-Refs (`schema/company_secrets*.ts`, `docs/deploy/secrets.md`; Verschlüsselungsdetails [OFFEN]).
- [FAKT] Security-Advisories (API, abgerufen 2026-11-20), alle am 2026-04-16 veröffentlicht, Status „published“ (Fix-Stand im Klon nicht verifiziert -> [OFFEN]):
  - GHSA-vr7g-88fq-vhq3 **kritisch**: OS-Command-Injection via Workspace `cleanupCommand`.
  - GHSA-47wq-cj9q-wpmp **kritisch**: Cross-Tenant Agent-API-Token-Minting (fehlende `assertCompanyAccess`).
  - GHSA-gqqj-85qm-8qhf **hoch**: `codex_local` erbte ChatGPT/OpenAI-verbundenes Gmail und konnte echte Mails senden (Credential-Vererbung vom Host!).
  - GHSA-p7mm-r948-4q3q mittel: Approval-Attribution-Spoofing (`decidedByUserId` client-kontrolliert).
  - GHSA-fpw4-p57j-hqmq mittel: Stored XSS via `javascript:`-URLs.
  - Weitere in der API-Seite nicht vollständig ausgewertet ([OFFEN], nur erste Einträge gelesen).
- [ANNAHME] Reifegrad Security: schnell gewachsenes Projekt mit Mandanten-/AuthZ-Lücken in der Vergangenheit; Hardening von Seiten ADC nötig.
- [FAKT] `SECURITY.md`: Meldung via GitHub Security Advisory.

## 6. Gap-Analyse gegen ADC-Anforderungen (Master-Prompt §0/§2/§5)
| ADC-Anforderung | Status | Beleg / Lücke |
|---|---|---|
| Org/Rollen/Reporting-Linien | abgedeckt | `agents.reportsTo`, companies, Teams-Katalog |
| Abteilungen | teilweise | keine Departments-Tabelle; via Teams/Projekte |
| Scheduler/Heartbeat | abgedeckt | `agent_wakeup_requests`, `routines`, `heartbeat_runs` |
| Ticketsystem intern | abgedeckt | `issues`, goals, projects (aber ADC plant Linear als Board -> Doppelung/Sync nötig) |
| Approval/HITL-Gates | teilweise | approvals + Execution-Policy (Review/Approval) vorhanden; kryptografische Signatur-Freigabe, Risiko-Score, Rollback-Plan fehlen [OFFEN] |
| Audit-Log | teilweise | `activity_log` ohne Hash-Kette/Signatur/PQC |
| Kostenlimits/Budgets | abgedeckt | budget_policies, Pause bei Limit |
| Kill-Switch | teilweise | Agent pausieren/stoppen, `automatic_run_brakes`; globaler Not-Aus [OFFEN] |
| Agent-Isolation (rootless Podman/MicroVM) | fehlt/teilweise | Default Host-Prozess mit skip-permissions; Isolation nur über optionale Sandbox-Provider (extern/Cloud, nicht lokal MicroVM) |
| Datenklassifizierung (Public/Confidential) & Modell-Tier-Routing | fehlt | `ai_connection_routing` existiert, Klassifizierungs-Gate nicht gefunden [OFFEN] |
| Lokale Modelle/Ollama | teilweise | opencode/pi/process-Adapter möglich; kein First-Class [OFFEN] |
| Secret Store + Rotation, Vault | teilweise | Eigener Store; Rotation/OpenBao-Anbindung [OFFEN] |
| PQC (ML-KEM/ML-DSA) | fehlt | Keine Treffer; Node-Stack, nicht Rust |
| SSO/MFA/Passkeys | teilweise | Better Auth (Fähigkeiten [OFFEN]) |
| Linear-MCP-Anbindung | fehlt | nicht gesucht/vorhanden [OFFEN]; MCP-Server-Paket `packages/mcp-server` vorhanden |
| Multi-Company/Mandanten | abgedeckt | Company-Scoping (mit Advisory-Historie) |
| Memory/Second Brain | teilweise | Plugin `plugin-llm-wiki`, Dokumente; Obsidian/Nextcloud/pgvector [OFFEN] |
| OpenTelemetry/Observability | teilweise | `agent-observability.md`, `company_observability` [OFFEN] |
| Dashboard | abgedeckt | React-Board-UI (TypeScript, passt zu ADC-Dashboard) |
| BPMN/n8n-Prozessengine | fehlt | nicht vorhanden |
| Rust-Sicherheitskern | fehlt | Stack Node/TS |
| Lizenz kommerzielle Nutzung | abgedeckt | MIT |

## 7. Erste Adopt/Extend/Build-Einschätzung
- [EMPFEHLUNG] **Extend als Plattformkandidat, aber nicht Fork-Fundament ohne Tiefenprüfung.** Je Komponente: Org/Rollen, Scheduler, Budgets, Dashboard, Ticket-Kern = Adopt; Approval/HITL, Audit (Hash-Kette+Signatur), Isolation, Datenklassifizierung/Routing = Extend (ADC-Policy-Schicht davor/daneben, ggf. Plugin-System `packages/plugins/sdk` nutzen); PQC, Rust-Sicherheitskern, BPMN, Linear-Sync = Build.
- [EMPFEHLUNG] Option D (Plattform + ADC-Sicherheits-/Policy-Schicht) aus ADR 0 favorisiert gegenüber Fork; Grund: hohe Upstream-Änderungsrate (Releases ~2-3 Wochen, mehrere Commits/Tag), Fork-Drift teuer.
- [EMPFEHLUNG] Erst-Test (nur mit Freigabe, in QEMU-VM): `local_trusted`, kein Netzwerk-Zugriff, Wegwerf-API-Keys, keine echten Logins (~/.codex/~/.claude) in der VM, wegen GHSA-gqqj-85qm-8qhf und skip-permissions-Default.
- [EMPFEHLUNG] Vor ADR 0: Advisories auf Fix-Stand im Code prüfen (Grep `assertCompanyAccess` in `server/src/routes/agents*`, `cleanupCommand`), `local-process-sandbox` und `agent-permission-defaults.md` lesen, Anzahl weiterer Advisories erheben.

## 8. Offene Punkte
Siehe [OFFEN] oben; zusätzlich: Verhältnis zu Trinity (separate Analyse), paperclip.ing/docs Online-Abgleich, Gesamt-Commitzahl, Ressourcenbedarf (RAM/CPU) im Betrieb, Node-Version auf Host/VM, Build-Toolchain für native Module.
