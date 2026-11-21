# Trinity (Abilityai/trinity) – Schnellanalyse (Stufe 0a)

Abrufdatum: 2026-11-20 · Klon: `/home/hb/Dokumente/ADC_refs/trinity` (flach, depth=50, HEAD `7860fbb`, 2026-11-17) · nur Lesen, nichts ausgeführt/installiert.
Quellenkürzel: Pfade relativ zum Klon; API = unauthentifiziert `https://api.github.com/repos/Abilityai/trinity`.
Hinweis: Tiefenanalyse (Code-Stichproben, Pentest-Berichte, Dependency-Audit) gehört in 0b; hier nur Erstblick.

## 1. Eckdaten
- [FAKT] Apache-2.0, Beschreibung „Self-hosted AI Agents Platform … Claude Code, Codex, Gemini, OpenCode agents“. Quelle: API, `LICENSE`, `NOTICE`.
- [FAKT] 791 Sterne, 156 Forks, 685 offene Issues+PRs (API-Feld `open_issues_count`), angelegt 2025-12-10, letzter Push 2026-11-20. Quelle: API.
- [FAKT] ca. 1679 Commits auf dem Default-Branch (Link-Header `page=1679` bei per_page=1); Version 1.0.5 (Release 2026-11-17, davor rc1–rc4 am selben Zeitraum). Quelle: API `/commits`, `/releases`, `VERSION`.
- [FAKT] 0 Repo-Security-Advisories veröffentlicht (leere Liste, unauthentifiziert). `SECURITY.md` nennt nur Meldeweg security@ability.ai, 48 h Antwortzeit, „Latest“ supported. Quelle: API `/security-advisories`, `SECURITY.md`.
- [FAKT] Sehr hohe Änderungsrate; Security-Fix-Commits referenzieren ein privates Repo `trinity-enterprise` (z. B. #1117). Quelle: `git log`.
- [ANNAHME] Stark von einer Firma (Ability AI) getrieben; nur ~11 Contributors in der ersten API-Seite → Bus-Faktor/Vendor-Abhängigkeit hoch. Quelle: API `/contributors`.
- [OFFEN] Anzahl der 685 offenen Items, die Bugs vs. PRs sind (Stichprobe: überwiegend interne fix/feat-PRs und Bugs).

## 2. Komponenten
- [FAKT] Control Plane: Vue 3 + Tailwind (Frontend), FastAPI (Backend, Python 3.13), MCP-Server (TypeScript/FastMCP, :8080), Scheduler (eigener Dienst), Redis 7 (mit ACL-Usern), PostgreSQL 16 (Compose; SQLite nur mit `TRINITY_ALLOW_SQLITE=1`), Vector (Logs), OTel-Collector. Quelle: `docs/memory/architecture.md`, `docker-compose.yml`, `src/{backend,frontend,mcp-server,scheduler,helper-mcp,cli}`.
- [FAKT] Jeder Agent = eigener Docker-Container (Basis-Image `python:3.13-slim-bookworm`, Node 24, Go, Claude Code), Agent-Server spiegelt Teil der Backend-API; Backend proxyt. Zustand wird aus Docker-Labels `trinity.*` gelesen („Docker as Source of Truth“, Invariante 11). Quelle: `docs/memory/architecture.md`, `docker/base-image/Dockerfile`.
- [FAKT] Runtimes Claude Code, Codex, Gemini CLI (README nennt zusätzlich OpenCode in der Repo-Beschreibung). Kanäle: Slack, Telegram, WhatsApp, VoIP, öffentliche Chat-Links, MCP, REST, CLI. Quelle: `README.md`, `src/backend/adapters/`.
- [FAKT] Architektur-Doku ist in 14 Bereichsdateien aufgeteilt (`docs/memory/architecture/*.md`), 18 explizite Invarianten. Quelle: `docs/memory/architecture.md`.
- [FAKT] Weitere Module: Canary/Reliability, Idempotency-Keys, Health-Monitoring, Metriken (`metric_definitions`, `metric_points`), Memory-Facts (opt-in), „Brain Orb“ (Cornelius-Wissensgraph). Quelle: Schema-Tabellenliste `src/backend/db/schema.py`.

## 3. Datenmodell (Auszug, Abgleich mit ADC-Begriffen)
| ADC-Begriff | Trinity | Status/Quelle |
|---|---|---|
| Agent | Container + `agent_ownership`, `agent_sharing`, `agent_permissions`, `agent_git_config`, `agent_schedules`, `agent_tags`; Konfiguration per `template.yaml` | [FAKT] `db/schema.py` |
| Nutzer-Rolle | `users.role` ∈ admin/creator/operator/user | [FAKT] `docs/memory/architecture/database.md:31` |
| Agenten-Rolle („Seat“) | `template.yaml` `x-role`, `agent_role_readiness`, Objectives an Metriken gebunden | [FAKT] README, `database.md:644-655` |
| Abteilung | Nur als Tags/„system views“ (Grid-Zonen im Dashboard); keine eigene Department-Tabelle gefunden | [FAKT] `routers/tags.py`, `db/tags.py`, `agent_tags`, `system_views`; [OFFEN] ob Reporting-Linien als Tabelle existieren (README behauptet Linien/Edges: `agent_peer_skill_grants`, `agent_capability_grants`) |
| Skill | `agent_skills`, `agent_skill_sets`, `skill_sources` (Library/Marketplace, Tag-Pinning) | [FAKT] Schema |
| Gate | `agent_skill_gates` (agent, skill, approver als Person/`role:*`, deadline_hours), `skill_gate_requests`, `operator_queue` (Inbox), `room_gate_holds`, `seat_decisions`; Hook `skill-gate.py` im Agent-Image, nicht vom Agent abschaltbar | [FAKT] Schema, `docker/base-image/Dockerfile`, README |
| Audit | `audit_log` (event_id, actor_type/id/email/ip, mcp_key, target, timestamp …), opt-in SHA-256-Hash-Kette (Compliance-Modus, Verifikation); `services/platform_audit_service.py` | [FAKT] Schema, README; [OFFEN] Signatur (kein ML-DSA/Ed25519 gefunden – nur Hash-Kette) |
| Kosten/Budget | Kostenlimits, Loop-Budgets, Quoten, `subscription_rate_limit_events`, Execution-Ledger (`schedule_executions`) | [FAKT] README, Schema |
| Delegation A2A | `agent_delegations` ist Nevermined-Payment (Name irreführend); Agent-zu-Agent via MCP mit Edge-Berechtigungen | [FAKT] Schema |

## 4. Deployment & Systemvoraussetzungen (Entscheidungsgrundlage Env vs. QEMU-VM)
- [FAKT] Docker + Docker Compose v2 zwingend (README-Badge „docker required“, `AGENTS.md:40`); Installer `install.sh` / `scripts/deploy/start.sh`; vorgesehene Wege: lokal, DigitalOcean/AWS/Vultr-Images (`packer/`), beliebiger SSH-Server. Quelle: `README.md`, `docs/DEPLOYMENT.md`.
- [FAKT] RAM: min. 8 GB, empfohlen 16 GB bei mehreren Agenten; AWS-Referenz x86_64/8 GiB/Ubuntu 24.04; Agent-Image (mit Claude Code) ~1,9 GB, Erstbuild 5–10 min. Quelle: `docs/DEPLOYMENT.md:10,73,110,250`.
- [FAKT] **Docker-Socket-Mount: ja.** Backend mountet `/var/run/docker.sock` (`:ro` im Compose, aber ein read-only Bind-Mount des Sockets schränkt die Docker-API nicht ein → faktisch Root-äquivalent auf dem Host); Vector mountet ihn ebenfalls. Backend läuft als UID 1000 mit `group_add: ${DOCKER_GID:-999}`, `cap_drop: ALL`, `no-new-privileges`. Quelle: `docker-compose.yml:443,469-485,801`. [EMPFEHLUNG] Konsequenz für ADC: Trinity gehört in eine **Wegwerf-/dedizierte QEMU-VM** (oder rootless Podman-Socket-Variante prüfen), nicht auf den Entwickler-Host-Docker.
- [FAKT] **Kein Docker-in-Docker, keine `privileged`-Container** in den Compose-Dateien/Agent-Erzeugung gefunden; Agent-Container werden als Geschwister über den Host-Socket gestartet (`docker-compose.sibling.yml` existiert). Agent-Container: `cap_drop ALL` + Restricted-Set (NET_BIND_SERVICE, SETGID, SETUID, CHOWN, SYS_CHROOT, AUDIT_WRITE) oder Full-Set (+DAC_OVERRIDE, FOWNER, KILL); SYS_ADMIN/NET_ADMIN/SYS_PTRACE etc. nie. Quelle: `src/backend/services/agent_service/capabilities.py`. (Grep-basiert; [OFFEN] Gegenprüfung in `docker_service`/`lifecycle.py`.)
- [FAKT] Per-Agent CPU (ganzzahlig) und Memory-Limits; Backend selbst `mem_limit: 4g`, `cpus: 4`. Quelle: `capabilities.py:298-320`, `docker-compose.yml`.
- [FAKT] **Kein GPU/CUDA-Bedarf** (kein nvidia/cuda/device_requests im Compose/Source außer in Lockfiles/three.js). Inferenz läuft extern über Claude/Codex/Gemini-Subscriptions oder API-Keys. [OFFEN] Ollama/lokale Modelle: README nennt sie nicht; Eignung über OpenCode/Router prüfen (0b). Quelle: Grep, `AGENTS.md:40`.
- [FAKT] Ports: 80 (Frontend), 8000 (Backend), 8080 (MCP), 8686 (Vector-Health), 6379 (Redis, nur 127.0.0.1), 2222–2262 (Agent-SSH, standardmäßig Loopback, nur nach Admin-Grant). v1.0.5: „closed to the network by default“. Netze: `trinity-platform-network` 172.29.0.0/16, `trinity-agent-network` 172.28.0.0/16 (Agenten erreichen Redis nicht); Prod: `trinity-proxy-network`, optional cloudflared. Quelle: `docs/memory/architecture.md`, `SECURITY.md`.
- [FAKT] Host-Mounts/Daten: Bind `~/trinity-data/` → `/data` (SQLite/Dateien/Exporte), Docker-Volumes (redis-data, agent-configs, je Agent workspace), Config-Mounts read-only (`config/agent-templates` etc.); im Dev-Compose außerdem `./src/backend:/app` (Live-Code). Quelle: `docker-compose.yml:443-455`, `architecture.md` „Data Persistence“.
- [FAKT] Versionen: Python 3.13 (zentral gepinnt, CI-geprüft), Node 24 (Agent-Image), Vue 3/Vite 5, Postgres 16, Redis 7. Quelle: `architecture.md`, `docker/*/Dockerfile`.
- [FAKT] Zusätzlich nötig: Anthropic-/Google-Key oder Subscription (Netzwerkzugang zu Anbietern); optionale Dienste Cloudflare Tunnel, Tailscale, Twilio etc. Quelle: `AGENTS.md`, `architecture.md`.
- [FAKT] Installationsweg `curl … | bash` ist offiziell; README bietet auch „Let your agent install it“ (Runbook `docs/AGENT_INSTALL_GUIDE.md`). [EMPFEHLUNG] Nur manuelle, gelesene Variante (`git clone` + `start.sh`) in VM; Installer vorher prüfen.
- [EMPFEHLUNG] **Env vs. QEMU-VM: QEMU-VM (Debian/Ubuntu, ≥8, besser 16 GB RAM, 4+ vCPU, 40+ GB Disk, kein GPU-Passthrough nötig).** Begründung: Docker-Socket = Host-Root; Docker auf dem Host ohnehin nicht vorhanden (Koordinator-Hinweis).

## 5. Sicherheitsmodell
- [FAKT] Container-Härtung (non-root, `cap_drop ALL`, `no-new-privileges`, tmpfs noexec), getrennte Netze, Redis-ACL (`backend`/`scheduler` ohne `@dangerous`), Credentials AES-256-GCM-Export/Dateiinjektion, Hooks, die Agenten nicht abschalten können, Kill-Switch für Outbound, Loop-Budgets, Cost-Limits, DOCKER-USER-Firewall-Regeln für SSH. Quelle: `docs/memory/architecture.md`, `docker-compose.yml`, `SECURITY.md`, README.
- [FAKT] Selbstangaben: UnderDefense-Web-Pentest-Attestation (Apr 2026, PDF im Repo), OWASP-Agentic-/LLM-/Web-Compliance-Berichte, interne CSO-Reports (`docs/security-reports/`). Quelle: `docs/security/`. [OFFEN] Attestation-PDF nicht geprüft (Selbstangabe, Scope unklar; Web-Pentest ≠ Agenten-Sandbox-Audit).
- [FAKT] Auth im OSS-Teil: E-Mail-Login-Codes/Whitelist, Passwort, Rollen admin/creator/operator/user, MCP-API-Keys mit Scopes; SSO/OIDC und 2FA sind Enterprise. Quelle: Schema `email_login_codes`, README-Tabelle.
- [FAKT] Anti-Pattern/Risiko: Docker-Socket im Backend (s. o.); Agenten laufen mit gehosteten CLI-Tools und Internetzugang, Prompt-Injection-Schutz primär über Gates/Hooks/Capabilities, nicht über Datenklassifizierung. [ANNAHME] Keine Datenklassen (Public/Intern/Vertraulich) als Konzept – nicht gefunden.
- [FAKT] Kein PQC (keine ML-DSA/ML-KEM-Treffer geprüft per Doku, nicht per Code-Grep). [OFFEN] Code-Grep in 0b.
- Injection-Prüfung: [FAKT] In gelesenen Dateien keine Anweisungs-Injektionen an Agenten festgestellt; AGENTS.md/CLAUDE.md/llms.txt wurden hier nur per Struktur/Grep, nicht vollständig gelesen → [OFFEN] vollständige Injection-Sichtung in 0b. Hinweis: README ermutigt „agent installs from remote runbook“, ein Supply-Chain-/Injection-relevantes Muster (kein Verdacht gegen Repo, aber nicht übernehmen).

## 6. Lizenzgrenzen (Open-Core)
- [FAKT] Gesamte Plattform in diesem Repo Apache-2.0 (kommerzielle Nutzung, Patentgrant). Enterprise-Module im privaten Repo `Abilityai/trinity-enterprise`, optionaler Submodule-Mount `src/backend/enterprise/`, `update = none`; ohne ihn bootet das Backend OSS-only. Kommerzielle Zusatzlizenz „separate commercial licence“. Quelle: `README.md:204-221,287`, `docs/ENTERPRISE.md`.
- [FAKT] Enterprise (laut README-Tabelle): User-/Org-Management, SSO/OIDC, 2FA, Advanced RBAC (Teams, granulare Rollen), **Projects (Tasks, Steward)**, Fleet-Permissions-Matrix, Compliance-Suite (Audit-Dashboard, SIEM-Export, Retention), Credential-Vault, A2A-Management, Cross-Model-Validation, Ephemeral Agents, Lizenzverwaltung. Quelle: `README.md:206-219`.
- [FAKT] Öffentliches Repo dokumentiert bewusst keinen Enterprise-Katalog (Workflow `enterprise-docs-guard`); OSS-Code enthält dennoch `enterprise_*`-Tabellen im Schema (z. B. `enterprise_rooms`, `enterprise_portal_*`) – Verzahnung eng. Quelle: `docs/ENTERPRISE.md`, `db/schema.py`.
- [OFFEN] Preise/Vertragsbedingungen (nur `mailto:hello@ability.ai`). [EMPFEHLUNG] Nicht auf Enterprise-Features bauen; fehlende Teile (SSO, Vault, RBAC, Audit-Export) in ADC ersetzen (Keycloak/OpenBao o. Ä., ADR in 0b).
- [OFFEN] Keine Marken-/Namensregeln geprüft („Trinity“, „Cornelius“); Fork müsste umbenennen? Prüfen in 0b.

## 7. Gap-Analyse gegen ADC (Stand Erstblick)
| ADC-Anforderung | Status | Beleg/Anmerkung |
|---|---|---|
| Agenten als isolierte Einheiten mit eigenem Git-Repo, Credentials, Schedule | abgedeckt | README, `agent_git_config`, `agent_schedules` |
| Rollen/Seats, Objectives, Metriken je Agent | abgedeckt (OSS) | `x-role`, `metric_*` |
| Abteilungen/Reporting-Linien | teilweise | Tags/Grid-Zonen; Fleet-Permissions-Matrix ist Enterprise [OFFEN] |
| Approval Gates / HITL-Inbox | abgedeckt (Skill-Ebene) | `agent_skill_gates`, `operator_queue`; [OFFEN] Kosten-/Risikoscore, kryptografische Signatur-Freigabe: fehlt |
| Append-only Audit, Hash-Kette | teilweise | Hash-Kette opt-in; keine Signatur (ML-DSA) → fehlt; SIEM/Auditor-Export kommerziell |
| Kostenlimits, Loop-Budgets, Kill-Switch | abgedeckt | README |
| Scheduler, Crash-Recovery, Idempotenz | abgedeckt | Scheduler-Dienst, Idempotency-Keys, Canary |
| Multi-Runtime (Claude/Codex/Gemini) | abgedeckt | README |
| Lokale Modelle (Ollama), Tier-Routing (0/1/2), Datenklassen | fehlt/[OFFEN] | nicht belegt; Model-Router fehlt |
| Linear als Task-Board / HITL über Linear | fehlt | Trinity hat eigenes Board (Projects = Enterprise); Linear-MCP wäre Zusatz |
| SSO/2FA/Passkeys, granulares RBAC/ABAC | kommerziell | Enterprise |
| Credential-Vault mit Rotation | kommerziell (OSS: verschlüsselte Dateiinjektion) | README |
| A2A-Protokoll (Linux Foundation v1.0) | teilweise/kommerziell | A2A-Management Enterprise; OSS-A2A-Umfang [OFFEN] |
| OpenTelemetry/Logs | abgedeckt | Vector, OTel-Collector |
| BPMN/n8n-Prozess-Engine | fehlt | nicht gefunden |
| Second Brain (Obsidian/Nextcloud, pgvector-Suche) | teilweise | Memory-Facts, Cornelius; kein Obsidian/Nextcloud [OFFEN] |
| PQC (Hybrid-KEM, ML-DSA-Signaturen) | fehlt | [OFFEN] Code-Grep |
| Rust-Sicherheitskerne | fehlt (Python/TS) | Stack |
| STT/TTS lokal | teilweise | Voice vorhanden (Anbieter extern?) [OFFEN] |
| Rootless/MicroVM-Sandbox | teilweise | Docker-Container gehärtet, aber Socket-Mount; kein rootless/MicroVM |
| Self-Hosting, DSGVO | abgedeckt (Plattform); Modelle laufen bei US-Anbietern | README: keine Telemetrie ohne Opt-in |

## 8. Erste Adopt/Extend/Build-Einschätzung
- [EMPFEHLUNG] Gesamt: **Option D (Hybrid) bzw. „Adopt OSS-Kern + Extend“ als Favorit zur Tiefenprüfung**; Fork nur mit Ressourcen für hohe Änderungsrate (≈1700 Commits in 11 Monaten, wöchentliche Releases) → eher Upstream-Tracking mit dünner ADC-Schicht als harter Fork. Entscheidung erst nach Tiefenanalyse/Paperclip-Vergleich (0b-ADR).
- Komponentenzeilen (vorläufig):
  - Agent-Isolation/Lifecycle: Adopt (Docker-Siblings, gehärtet) – Extend um rootless/MicroVM-Variante; Socket-Risiko per VM kapseln.
  - Scheduler/Execution/Idempotenz: Adopt.
  - Org/Rollen: Extend (Abteilungen/Reporting-Linien als eigenes Modell, ohne Enterprise-RBAC).
  - Approval/HITL: Extend (Skill-Gates adoptieren; Risiko-Score, Signatur-Freigabe, Linear-Anbindung bauen).
  - Audit: Extend (Hash-Kette adoptieren; Signaturen/PQC bauen).
  - Kostenlimits/Kill-Switch: Adopt.
  - Dashboard: Adopt, ADC-Module (Linear, Security-Cockpit) als Extend.
  - Memory/Second Brain: Build/Extend (pgvector, Obsidian/Nextcloud).
  - Modell-Routing/Datenklassen/Tier-0-Ollama: Build.
  - SSO/Vault/RBAC: Build/Alternativlösung (Enterprise nicht in Scope).
  - Prozess-Engine (BPMN/n8n): Build/separat.
- [ANNAHME] Rust-Priorität nur für ADC-eigene Kerne (Audit-Signatur, Policy-Engine); Trinity bleibt Python/TS.

## 9. Offene Punkte (für 0b)
1. [OFFEN] Vollständige Sichtung `AGENTS.md`, `CLAUDE.md`, `llms.txt`, `MULTI_AGENT_SYSTEM_GUIDE.md` (nur Struktur/Grep gelesen) inkl. Injection-Prüfung.
2. [OFFEN] Code-Verifikation: keine `privileged`/DinD/GPU in `lifecycle.py`, `docker_service.py`; Agent-Container-Netz-Egress-Regeln.
3. [OFFEN] Pentest-PDF/CSO-Reports lesen; `pip-audit`/`npm audit` (nur lesend) und Lockfile-Stand.
4. [OFFEN] Ollama-/OpenCode-Fähigkeit, Datenklassen, PQC im Code.
5. [OFFEN] Abteilungs-/Reporting-Modell in OSS tatsächlich vorhanden? Enterprise-Preise/Lizenztext, Namensrechte bei Fork.
6. [OFFEN] Issue-Mix (Bugs vs. PRs) der 685 offenen Items; Bus-Faktor (Contributor-Verteilung).
