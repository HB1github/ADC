# 00 – Adopt/Fork/Build-Analyse (Trinity, Paperclip, Eigenbau)

Stand: 2026-11-20 · Begleitanalyse zu `/home/hb/Dokumente/ADC/DECISIONS/ADR-0001-adopt-fork-build.md` · Autor: Recherche-Agent Stufe 0b, Verantwortlicher: Hakan.
Epistemik: [FAKT] (+Quelle) / [ANNAHME] / [EMPFEHLUNG] / [OFFEN]. Zahlen zu Sternen, Commits, Issues, Releases, Versionen sind [VERALTET-RISIKO].

## 0. Quellen

Lokal (gelesen):
- Q1 `/home/hb/Dokumente/ADC/docs/iteration-0/references/TRINITY_FIRST_LOOK.md` (Klon HEAD `7860fbb`)
- Q2 `/home/hb/Dokumente/ADC/docs/iteration-0/references/TRINITY_TEST.md` (v1.0.5, Commit `87e21ff`, Test in QEMU-VM)
- Q3 `/home/hb/Dokumente/ADC/docs/iteration-0/references/PAPERCLIP_FIRST_LOOK.md` (HEAD `2898acee`)
- Q4 `/home/hb/Dokumente/ADC/docs/iteration-0/references/PAPERCLIP_TEST.md` (HEAD `f7db7312`, Test in QEMU-VM)
- Q5 `/home/hb/Dokumente/ADC/docs/iteration-0/inputs/FAC_ideas.md` (nur Ideen, keine Architekturvorgabe)
- Q6 `/home/hb/Dokumente/ADC/docs/iteration-0/hardware_inventory.md`, `/home/hb/Dokumente/ADC/ADC_Master_Prompt.md`

Eigene ergänzende Abrufe (Abrufdatum 2026-11-20, `gh api` nur lesend, plus Klon-Dateien unter `/home/hb/Dokumente/ADC_refs/`):
- Q7 `gh api repos/Abilityai/trinity` und `.../license` (https://api.github.com/repos/Abilityai/trinity) – Lizenz Apache-2.0, `LICENSE` = Standardtext Apache 2.0 (202 Zeilen, §6 Trademarks)
- Q8 `gh api repos/Abilityai/trinity-enterprise` -> HTTP 404 (privat bzw. nicht öffentlich auflösbar)
- Q9 `gh api repos/Abilityai/trinity/contributors`, `.../releases`, `search/issues` (https://api.github.com/repos/Abilityai/trinity)
- Q10 `gh api repos/paperclipai/paperclip`, `.../contributors`, `.../releases`, `search/issues`, `.../security-advisories` (https://api.github.com/repos/paperclipai/paperclip)
- Q11 Klon Trinity: `README.md` Z. 204-221 (Open-Core-Tabelle), `docs/ENTERPRISE.md`, `NOTICE`, `.env.example`, `docker-compose.prod.enterprise.yml`
- Q12 Klon Paperclip: `LICENSE` (MIT), `packages/plugins/sdk/README.md`, `docs/adapters/{external-adapters,process}.md`, `packages/shared/src/telemetry/config.ts`
- Referenz-URLs: https://github.com/Abilityai/trinity , https://github.com/paperclipai/paperclip

## 1. Lizenz- und Enterprise-Grenze

### Trinity
- [FAKT] Repo-Lizenz Apache-2.0 (Q7, Q11 `LICENSE`, `NOTICE`: "Copyright 2025-2026 Ability AI"). Kommerzielle Nutzung, Fork und Patentgrant erlaubt; §6 schließt Nutzung von Namen/Marken des Lizenzgebers aus -> ein Fork muss unter anderem Namen laufen (Namens-/Markenregeln darüber hinaus [OFFEN], nicht gefunden).
- [FAKT] Open-Core: Enterprise-Module liegen in privatem Repo `Abilityai/trinity-enterprise` (Q8: 404 für uns), optional als Submodule nach `src/backend/enterprise/`, "separate commercial licence" (Q11 README, `docs/ENTERPRISE.md`). Ohne Submodul bootet Backend "OSS-only" (Q2 §4: `edition: oss`, `enterprise_features: []`).
- [FAKT] Enterprise-Katalog laut README-Tabelle: User/Org-Management, SSO (OIDC), 2FA, Advanced RBAC, Projects (Tasks, Steward), Fleet-Permissions-Matrix, Compliance-Suite (Audit-Dashboard, SIEM-/Auditor-Export, Retention), Credential-Vault, A2A-Management, Cross-Model-Validation, Ephemeral Agents, Lizenzverwaltung.
- [FAKT] Das öffentliche Repo dokumentiert absichtlich keinen Enterprise-Katalog (Workflow `enterprise-docs-guard`), enthält aber `enterprise_*`-Tabellen im OSS-Schema (Q1 §6). Folge: Schema-Kopplung; Upstream-Migrationen können Enterprise-Tabellen berühren, die wir nicht nutzen.
- [FAKT] Sicherheitsfixes werden teilweise im privaten Repo geführt (Q1 §1: Commits verweisen auf `trinity-enterprise`); 0 veröffentlichte GitHub-Advisories (Q1). [ANNAHME] "0 Advisories" ist deshalb nur begrenzt aussagekräftig.
- [OFFEN] Preise, Vertragsbedingungen, Wettbewerbsklauseln der Enterprise-Lizenz (nur `mailto:hello@ability.ai`).
- [EMPFEHLUNG] Für ADC (Hakan = einziger Mensch) sind SSO/Org-Management/Advanced-RBAC/Fleet-Matrix fachlich kaum relevant; relevant sind nur Credential-Vault, Compliance-Export und 2FA -> diese würden ohnehin über ADC-Schicht (OpenBao o. Ä., eigener Audit) gelöst. Enterprise-Lizenz wird **nicht** eingeplant.

### Paperclip
- [FAKT] MIT, "(c) 2025 Paperclip AI" (Q12 `LICENSE`, Q10 spdx MIT). Keine Open-Core-Grenze im Root gefunden (Q3 §1). Unterordner mit eigener Lizenz: `skills/*/LICENSE`, `packages/adapters/hermes/LICENSE`, `ui/public/brands/adapters/LICENSE`, `packages/shared/src/cliplab/LICENSE`, Katalog-Eintrag `speko-company-phone-agent/LICENSE` (Dateiliste per `find`; Inhalt der Einzellizenzen **[OFFEN]**, vor Nutzung je Teilpaket prüfen).
- [FAKT] Keine kommerzielle Parallelversion im Repo erkennbar; Geschäftsmodell [OFFEN].
- [ANNAHME] MIT + Marke "Paperclip" (Namensrechte [OFFEN]) -> Fork sollte ebenfalls umbenannt werden.

## 2. Wartungszustand und Community

| Merkmal | Trinity | Paperclip | Quelle |
|---|---|---|---|
| Alter | angelegt 2025-12-10 (ca. 11 Monate) | angelegt 2026-03-02 (ca. 8,5 Monate) | Q9, Q10 |
| Sterne / Forks [VERALTET-RISIKO] | 791 / 156 | 115.454 / 19.161 | Q9, Q10 |
| Offene Issues / PRs [VERALTET-RISIKO] | 642 / 42 | 3.992 / 2.968 | Q9, Q10 |
| Letzter Push | 2026-11-20 | 2026-11-20 | Q9, Q10 |
| Releases | v1.0.5 (2026-11-17) + rc1-rc4 in Tagen | Kalenderversion v2026.1117.0 (2026-11-18), davor 2026-11-06, 2026-10-23 (ca. 2-3 Wochen) | Q9, Q10 |
| Contributor-Konzentration | 11 Contributors; Top-1 = 839 von 1.528 Beiträgen (55 %), Top-3 = 82 % | erste API-Seite (100 Contributors): Top-1 = 5.546 von 8.194 (68 %); weitere Seiten nicht gelesen | Q9, Q10 (eigene Rechnung aus `contributors`) |
| Veröffentlichte Security-Advisories | 0 (Fixes teils privat) | 12 (Q4 §7; 5 davon kritisch laut Q3/Q4: vr7g, 47wq, 3xx2, 68qg, x8hx), 10 mit Patch-Version 2026.416.0 (April 2026), 1 neues (DNS-Rebinding, Juli 2026) ohne Versionsangabe, 1 (GHSA-gqqj) ohne Patch-Angabe | Q1, Q4 |
| Bus-Faktor | hoch riskant (Firma, 1-3 Personen) | Firma + große Community; Konzentration trotzdem hoch | Q9, Q10 |
| Selbstangaben Security | Pentest-Attestation UnderDefense 04/2026 (PDF nicht geprüft) | keine | Q1 |

- [FAKT] Beide Projekte sind aktiv (täglich Pushes). Beide ändern sich schnell; Trinity-Doku ist in 14 Bereichsdateien mit 18 Invarianten gegliedert (Q1 §2), Paperclip hat 198 Schema-Dateien und 498 DB-Migrationen (Q3 §2, Q4 §1).
- [ANNAHME] Paperclips Community (Stern-/Fork-Zahl) senkt das Risiko "Projekt verschwindet", erhöht aber Hype-Risiko (viele Änderungen, Breaking Changes, Advisory-Historie). Trinity hat kleinere Community und Herstellerabhängigkeit (Ability AI).
- [OFFEN] Ob die Sternzahlen organisch sind (115k in 8 Monaten ist ungewöhnlich); für die Entscheidung unerheblich, solange das Design nicht auf Community-Support angewiesen ist.

## 3. Technischer Befund aus den Tests (verdichtet)

| Aspekt | Trinity v1.0.5 (Q1, Q2) | Paperclip f7db7312 (Q3, Q4) |
|---|---|---|
| Stack | Python 3.13/FastAPI, Vue 3, MCP-Server TS, Postgres 16, Redis 7 | Node >= 24, Express, React/Vite, Postgres (embedded oder extern), Drizzle |
| Dienste/Container Plattform | **8** (backend, frontend, mcp-server, scheduler, redis, postgres, vector, otel) + 1 Container je Agent | **1** Serverprozess (+ embedded Postgres, 23 Prozesse intern) |
| RAM Ruhe | ca. 1,5 GiB (8 Container, Frontend = Vite-Dev 997 MiB) | ca. 3 GB RSS (Server 2,16 GB + Postgres 0,8 GB, Momentaufnahme) |
| Installationsdauer in VM | 23 min 20 s Compose-Build + 120 s Agent-Image | 15 min 21 s `pnpm install` (netzgebunden), Start ca. 20 s |
| Disk | Images 3,5 GB + Agent-Image 2,1 GB | node_modules 1,8 GB + pnpm-Store 2,8 GB |
| Agent-Isolation | Container je Agent, `cap_drop ALL` + Cap-Set, **aber** passwortloses `sudo`, kein `no-new-privileges`, **kein Egress-Filter**; Backend mountet Docker-Socket (Host-Root-äquivalent) | Default `process`-Adapter **ohne Containment** als Server-User (Datei außerhalb Workspace schreibbar, Netz offen, sudo/Docker-Gruppe falls vorhanden); Sandbox nur über optionale Provider (Cloud/K8s) |
| Approval/HITL | Skill-Gates, `operator_queue` (Inbox), Antworten nur von Personen; kein Kosten-/Risikoscore, keine Signatur; Durchsetzung nicht getestet (kein Modell-Key) | Approvals + Execution-Policy; Hire-Gate praktisch verifiziert (pending -> 409 -> approve); Attribution serverseitig (Spoofing-Advisory behoben); kein Risikoscore/Signatur |
| Audit | `audit_log`, opt-in SHA-256-Hash-Kette, `/verify` getestet; keine Signatur | `activity_log` ohne Hash/Signatur, UPDATE/DELETE durch DB-Owner (Superuser) möglich, Anwendungscode löscht stellenweise selbst |
| Kosten/Budget | Limits, Loop-Budgets, Kill-Switch (README; Durchsetzung ohne Modell-Key nicht getestet) | Budgets je Agent/Projekt/Company, Pause bei Limit (Schema, README; nicht unter Last getestet) |
| Scheduler | eigener Dienst, Idempotenz, Canary | Heartbeat/Routines, `heartbeat/invoke` getestet |
| Org/Rollen | Rolle ("Seat") + Objectives (OSS); Abteilungen nur Tags; Reporting-Linien/Fleet-Matrix teils Enterprise | `reportsTo`-Baum, companies, Teams-Katalog; keine Departments-Tabelle; Rollen = Freitext + permissions jsonb |
| Dashboard | Vue 3 (UI nur per HTTP 200 geprüft) | React/TS-Board-UI (TypeScript, passt zur ADC-Dashboard-Sprache) |
| Memory | Memory-Facts opt-in, Cornelius-Graph; kein Obsidian/Nextcloud | Plugin `plugin-llm-wiki`, Dokumente; kein Obsidian/Nextcloud/pgvector belegt |
| Lokale Modelle (Ollama) | nicht belegt [OFFEN] (README nennt keine) | nur indirekt über `opencode-local`/`process`/`http`-Adapter; nicht first-class [OFFEN] |
| Erweiterbarkeit ohne Fork | MCP-Server, REST, Skill-Hooks (Gate-Hook im Agent-Image) | Plugin-SDK (`ctx.events.on`, `ctx.tools.register`, Connectors), externe Adapter (`docs/adapters/external-adapters.md`), `process`/`http`-Adapter |
| Telemetrie-Default | `.env.example`: `TELEMETRY_SHARING_ENABLED=true`, `OPERATOR_INTAKE_ENABLED=true` -> `intake.abilityai.dev` (muss abgeschaltet werden) | anonyme Telemetrie mit Opt-out per `PAPERCLIP_TELEMETRY_DISABLED=1`/`DO_NOT_TRACK=1`; Default-Zustand [OFFEN] |
| Offene Sicherheitsrisiken | Docker-Socket, offener Egress, sudo im Agent; Default-Compose bindet alle Interfaces; Swagger `/docs` unauthentifiziert | DNS-Rebinding-Advisory (Jul 2026) nicht abschließend widerlegt; `authenticated`-Modus, Skill-Import, Cross-Tenant, Ancestry-Check-Umgehung **ungetestet**; Host-Credential-Vererbung (GHSA-gqqj) nicht verifiziert |

## 4. Gap-Analyse gegen ADC-Alleinstellung (was keine Plattform liefert)

[FAKT] (Q1 §7, Q3 §6, Q2/Q4) Bei **beiden** Plattformen fehlen: 5-stufige Datenklassifizierung mit Local-First-Routing und Modell-Tiers, PQC-Signaturen (ML-DSA/SLH-DSA), Linear-basierte HITL-Freigabe, kryptografisch signierte Freigabe-Tokens, Risiko-/Kostenscore im Gate, Egress-Allowlist je Datenklasse, BPMN/n8n, Obsidian/Nextcloud-Memory, Rust-Sicherheitskern. Das ist deckungsgleich mit ADCs eigenem Mehrwert (Master-Prompt Abschnitt 0). Keine Plattform ersetzt diese Schicht; die Wahl betrifft nur Org/Scheduler/Dashboard/Isolation-Basis.

## 5. Optionen

### A) Trinity als Basis
- Stärken: Container je Agent (Isolation-Grundgerüst, erweiterbar auf rootless/MicroVM), Skill-Gates + Inbox, Hash-Kette bereits getestet, Scheduler mit Idempotenz/Canary, Kill-Switch/Loop-Budgets, Apache-2.0 mit Patentgrant, keine Advisory-Historie öffentlich.
- Schwächen: 8 Plattform-Container (verletzt Einfachheits-Gate "max. 3 neue Dienste", sofern man Plattform-Container einzeln zählt; Reduktion = Eingriff in Compose/Kern = Fork-Nähe), Docker-Socket im Backend (zwingend), Open-Core mit eng verzahnten `enterprise_*`-Tabellen, Hersteller-Bus-Faktor, Python/Vue-Stack passt nicht zur ADC-Sprachlinie (Dashboard TypeScript/React ist Wunsch, Vue ist Fremdkörper), keine lokalen Modelle belegt, Default-Telemetrie an, Linear nicht vorgesehen (eigenes Board, Projects = Enterprise).
- Aufwand ADC-Schicht: Egress-Filter, sudo entfernen, Risiko-Gate, Signaturen, Model-Router, Linear-Bridge. Gate-Erweiterungen liegen im Agent-Image-Hook und `skill_gate`-API -> eher Kern-Patches.

### B) Paperclip als Basis
- Stärken: ein Prozess + Postgres (passt zu Gate "max. 3 Dienste"), MIT, TS/React (passt zum ADC-Dashboard), Plugin-SDK und externe Adapter erlauben Erweiterung **ohne Fork**, Approval-/Hire-Gate praktisch verifiziert, Budgets/Pause, große Community.
- Schwächen: Default ohne Agent-Isolation (Prozess als Server-User), Audit nicht manipulationsgeschützt (UPDATE/DELETE möglich), 12 Advisories inkl. 5 kritischer, DNS-Rebinding-Advisory offen, sehr hohe Änderungsrate (Releases alle 2-3 Wochen, 498 Migrationen, 198 Schema-Dateien), eigenes Ticketsystem (Doppelung zu Linear), Rollen nur Freitext.
- Aufwand ADC-Schicht: Isolation-Wrapper (rootless Sandbox als Adapter/`process`-Kommando), Audit-Spiegel außerhalb der Plattform-DB, Policy-Broker, Linear-Bridge, Datenklassen-Gate.

### C) Beide nur als Muster, Eigenbau schlank
- Stärken: volle Kontrolle, Rust-Kern + schmale Python/TS-Orchestrierung, minimale Angriffsfläche und Dienstzahl, kein Upstream-Drift, FAC-Erkenntnisse (Fail-closed-Flags, Quarantäne, Injection-Fixtures, Integer-Mikro-EUR) direkt nutzbar.
- Schwächen: Org/Rollen/Scheduler/Dashboard/Budget/Recovery selbst zu bauen ist die größte Zeit-Position; verstößt gegen Leitprinzip "Vorbilder statt Neuerfindung" (ADR-Begründung nötig); Time-to-Value am langsamsten; FAC-Historie zeigt, dass ein Eigenbau-Rust-Workspace in Wochen nur ein "Sandbox-MVP mit 7 von 14 simulierten Akzeptanzpunkten" erreichte (Q5 §1, §4).

### D) Hybrid: Plattform + ADC-Sicherheits-/Policy-Schicht
- Kernidee: **Durchsetzung außerhalb der Plattform.** ADC-Core (Rust) hält Policy-Entscheidung, signiertes Audit, HITL-Token, Budget-Obergrenzen und ist der einzige Weg zu Seiteneffekten (Tool-Broker/MCP-Gateway, Sandbox-Launcher, Model-Router). Plattform liefert Org, Scheduler, Dashboard, Run-Verwaltung und ist austauschbar.
- Varianten: D1 mit Trinity, D2 mit Paperclip. Der Plattform-Teil ist bewusst ersetzbar (siehe ADR Exit-Kriterien).
- Schwächen: zwei Systeme mit zwei Wahrheiten (Plattform-State vs. ADC-State) -> klare Zuständigkeit nötig (siehe ADR §Konsequenzen); Integrationsaufwand.

## 6. Vergleichstabelle (1 = schlecht, 5 = gut; qualitative Bewertung, keine Messung)

| Kriterium | A Trinity | B Paperclip | C Eigenbau | D1 Hybrid Trinity | D2 Hybrid Paperclip |
|---|---|---|---|---|---|
| Kosten (Lizenz + Eigenaufwand) | 3 (Apache; Enterprise nicht nötig; mittlerer Aufwand) | 3 (MIT; mittlerer Aufwand) | 2 (höchster Eigenaufwand) | 2 (Plattform + Schicht, Kern-Patches) | 3 |
| Sicherheit | 3 (Isolation ok, Socket/Egress/sudo offen) | 2 (Default ohne Isolation, Advisory-Historie) | 4 (kleine Fläche, aber ungeprüfter Eigencode) | 4 (Durchsetzung extern, Socket per VM gekapselt) | 4 (Durchsetzung extern, Plattform nur nicht-vertrauenswürdige Verwaltung) |
| DSGVO / Selbsthosting | 3 (Default-Telemetrie an, abschaltbar; Modelle US) | 3 (Opt-out-Telemetrie; Modelle US) | 5 | 4 | 4 |
| Wartung / Upstream-Last | 2 (Hersteller-Bus-Faktor, ~1.700 Commits/11 Mon., Kopplung Enterprise-Schema) | 2 (hohe Änderungsrate, aber große Community) | 3 (nur eigener Code, aber alles selbst) | 3 | 3 |
| Lock-in | 3 (Open-Core-Sog) | 4 (MIT, kein Open-Core) | 5 | 4 (Plattform ersetzbar) | 4 |
| Skalierbarkeit (für 10-15 Rollen, 1 Nutzer) | 4 | 4 | 3 | 4 | 4 |
| Time-to-Value | 3 (8 Container, Docker nötig) | 4 (1 Prozess) | 1 | 3 | 4 |
| Einfachheits-Gate (max. 3 neue Dienste) | 1 (8 + ADC-Core + Ollama) | 4 | 5 | 1 | 4 (Paperclip, ADC-Core, Ollama) |
| Passung ADC-Sprachlinie/Dashboard | 2 (Python/Vue) | 4 (TS/React) | 5 | 2 | 4 |

[ANNAHME] Gewichtung: Sicherheit und Einfachheits-Gate zählen am meisten (Master-Prompt: "Standard = sicherste, einfachste, reversibelste Option"). D2 ist die einzige Variante, die in beiden gut abschneidet; A/D1 scheitert am Dienste-Gate ohne Kern-Eingriff.

## 7. Komponentenmatrix (Adopt / Extend / Build, Basis = D2 Paperclip)

| Komponente | Entscheid | Begründung |
|---|---|---|
| Org/Rollen | **Extend** | Paperclip liefert `companies`, `reportsTo`, Agent-CRUD (praktisch getestet). Rollen sind Freitext + jsonb; ADC-Pflichtfelder (`role_id`, `allowed_tools`, `forbidden_actions`, `data_classification_clearance`, `escalation_rules`, `kpis`, `budget_limit`, `audit_log_stream`, `model_tier`) lebt als **YAML in Git (ADC)** und wird per Sync nach Paperclip gespiegelt; ADC-YAML ist Quelle der Wahrheit. Kein Rollenkatalog in der Plattform-DB pflegen. |
| Scheduler | **Adopt** | Heartbeat/Routines/`wakeup` getestet, Crash-Recovery-Start nach ca. 20 s. Nicht neu bauen. Einziger Eingriff: Läufe starten nur über ADC-Sandbox-Launcher. |
| Approval/HITL | **Extend + Build** | Paperclip-Approval (Hire-Gate) adoptieren für Plattform-interne Ereignisse. Build: ADC-HITL (Linear-Issue als Freigabe-Inbox, Risiko-/Kostenscore, Rollback-Plan, signiertes Freigabe-Token, **Hakan alleiniger Entscheider**, Selbstfreigabe verboten). Seiteneffekt-Tools sind ohne gültiges ADC-Token nicht aufrufbar; Paperclip-Approval allein genügt nie. |
| Audit | **Build (Rust)**, Plattform-Log nur als Quelle | Paperclip `activity_log` ist manipulierbar (Q4 §6). ADC-Core schreibt eigenes append-only Audit (Hash-Kette + Signatur Ed25519+ML-DSA-Hybrid nach Crate-Prüfung, eigene SQLite/WAL außerhalb der Plattform-DB) und importiert Plattform-Events als Daten. Trinity-Hash-Kette (`/verify`) als Muster. |
| Kostenlimits | **Adopt + Extend** | Paperclip-Budgets (Cent-basiert, Pause bei Limit) adoptieren als erste Bremse; ADC-Core setzt eine **härtere, unabhängige Obergrenze** im Model-Router (Integer-Mikro-EUR, Muster FAC I8) und ist maßgeblich. Plattform-Budget darf höher nur nach ADC-Policy gesetzt werden. |
| Agent-Isolation | **Build** (kein Adopt) | Beide Plattformen liefern im Default keine ausreichende Isolation (Paperclip: Host-Prozess; Trinity: Socket, sudo, Egress offen). ADC-Sandbox-Launcher: rootless Podman/MicroVM-Variante als Adapter-Kommando, Egress-Allowlist je Datenklasse, keine Host-Credentials (Advisory GHSA-gqqj), kein sudo. Trinity-Muster (cap_drop, tmpfs noexec, Hooks nicht abschaltbar) übernehmen. |
| Dashboard | **Adopt**, ADC-Module als **Extend** (Plugin-UI) | Paperclip-Board-UI (TS/React) für Agenten/Runs/Budgets. ADC-Module (HITL-Inbox, Security-Cockpit, Audit-Verify, Datenklassen-Verstöße) via Plugin-SDK (`@paperclipai/plugin-sdk/ui`) oder getrennter schlanker Ansicht. Kein eigenes Voll-Dashboard in Iteration 1. |
| Memory | **Build (schlank)** | Beide Plattformen liefern keine Obsidian/Nextcloud/pgvector-Anbindung. Iteration 1: nur Markdown+Git (Obsidian-Vault), Quellenpflicht, Quarantäne-Idee (FAC I5); pgvector erst später (eigener ADR). Plattform-Memory (llm-wiki/Memory-Facts) nicht als Wahrheit nutzen. |

Ergänzend (nicht im Pflichtraster):
- Model-Router/Datenklassen: **Build** (ADC-Core, Ollama Tier 0, Klasse >= `Confidential` nie extern).
- Linear-Bridge: **Build** (ADC-Core).
- Prozess-Engine, Secret Store/SSO: eigene ADRs (nicht Teil von ADR-0001).

## 8. Fork-/Upgrade-Strategie (Detail)

- [EMPFEHLUNG] **Dünne ADC-Schicht, kein harter Fork.** Begründung: Upstream-Änderungsrate beider Projekte (Q1 §1, Q3 §1) macht einen gepflegten Fork zur Dauerlast; ein Einzelentscheider ohne Team kann sie nicht tragen.
- Integrationsflächen in Reihenfolge der Präferenz: 1. öffentliche REST-API und Plugin-SDK, 2. externer Adapter (`docs/adapters/external-adapters.md`), 3. `process`/`http`-Adapter-Kommandos, 4. Konfiguration/Env, 5. **Patch-Queue** (nur wenn 1-4 nicht reichen).
- Verbote: kein direkter Schreibzugriff auf die Plattform-DB; Lesezugriff nur über dokumentierte Sichten/API (498 Migrationen = Schema ist instabil); kein Einbau von ADC-Logik in Plattform-Kerncode.
- Pinning: Upstream per Release-Tag **und** Commit-Hash gepinnt (Paperclip z. B. v2026.1117.0, Trinity v1.0.5), Images/Pakete per Digest/Lockfile; Updates nie automatisch.
- Patch-Budget (hartes Limit): max. 5 Patches, jeder mit Upstream-Issue/PR-Versuch; Überschreiten = Auslöser für Review (siehe Exit-Kriterien).
- Upgrade-Rhythmus: monatlich oder bei kritischem Advisory (dann <= 7 Tage). Ablauf: VM-Snapshot (qcow2) -> Contract-Tests (Adapter-/Plugin-API, Approval-Flow, Budget-Pause, Health) -> Canary-VM -> HITL-Freigabe durch Hakan -> Produktivstand. Rollback = Snapshot + DB-Dump + vorheriger Tag.
- Contract-Tests sind Eigentum von ADC und prüfen nur Verhalten an den Integrationsflächen; sie sind der Frühwarner für Breaking Changes.
- Harter Fork nur, wenn ein Auslöser aus ADR-0001 §Exit/Fork-Kriterien eintritt **und** Hakan zustimmt.

## 9. Randbedingungen – Prüfung

| Randbedingung | Befund |
|---|---|
| Betrieb nur in QEMU-VM | [FAKT] beide in der VM getestet (Q2, Q4). Paperclip: Host unberührt, Port 3100 nur Loopback. Trinity braucht zusätzlich Docker-Daemon in der VM (Socket-Risiko bleibt in der VM). [EMPFEHLUNG] VM ohne Host-Bridging, ohne geteilten Browser, ohne Host-Logins; Ollama auf dem Host nur über dedizierten, eng gefilterten Endpunkt erreichbar. |
| MVP max. 3 neue Dienste | Zählweise [ANNAHME]: ein Dienst = ein dauerhaft laufender Prozess/Container mit eigener Schnittstelle, der neu betrieben werden muss. D2: (1) Paperclip inkl. embedded Postgres, (2) `adc-core` (Rust: Policy, Audit, HITL-Bridge, Router), (3) Ollama (Host). Sandbox = Werkzeug (rootless Podman), kein Dienst. **Linear ist externer SaaS-Dienst, kein neuer Betriebs-Dienst.** A/D1: 8 Trinity-Container + `adc-core` + Ollama = 10 -> verletzt das Gate. |
| Rust nur für Sicherheitskerne | `adc-core` = Rust (Policy-Entscheider, Audit-Signatur/Hash-Kette, Token-Prüfung, Tool-Broker). Router, Linear-Bridge, Sync, Plugin-UI = TS/Python (Migrationspfad per ADR). Paperclip/Trinity bleiben unverändert in ihrer Sprache. |
| Hakan alleiniger HITL-Entscheider | Plattform-User-Modell (Better Auth / Trinity-Rollen) wird nicht für Entscheidungsrechte genutzt: Freigabe-Tokens werden nur von ADC-Core gegen Hakans Schlüssel/Passkey geprüft. Agenten und Plattform-Admin-Konten können keine HITL-Freigabe erzeugen. Trinity-Enterprise-Mehrbenutzerfunktionen entfallen. |
| Hardware | [FAKT] RTX 3080 10 GB, 31 GB RAM (Q6). Beide Plattformen benötigen keine GPU (Q1/Q3). Plattform ca. 2-3 GB RAM; VM-Planung 8 GB RAM / 4 vCPU reicht für Plattform + 2 Agenten [ANNAHME, Last nicht gemessen]. Modelle laufen über Ollama auf dem Host (Modellwahl: separates Dokument). |

## 10. Risiken der Empfehlung (D2) – ehrlich

1. [FAKT] Paperclip-Isolation im Default unzureichend -> D2 ist **nur sicher**, wenn ADC-Sandbox-Launcher und Tool-Broker wirklich der einzige Pfad zu Seiteneffekten sind. Diese Annahme ist ungetestet [OFFEN] (Spike nötig).
2. [OFFEN] Ungetestete Paperclip-Flächen: `authenticated`-Modus, Skill-Import (GHSA-w8hx), Cross-Tenant, echter DNS-Rebinding-Test, Ancestry-Check-Umgehung (dieser Test wurde durch Policy abgebrochen; wird im ADR nicht als erledigt gewertet).
3. [ANNAHME] Externe Adapter/Plugin-SDK sind stabil genug; bei Kalenderversionierung mit 2-3-Wochen-Takt kann die SDK-API brechen -> Contract-Tests.
4. [FAKT] Paperclip hat 12 Advisories in 8 Monaten; weitere sind wahrscheinlich [ANNAHME]. Betrieb nur in der VM und hinter ADC-Broker begrenzt den Schaden, beseitigt ihn nicht.
5. [OFFEN] Telemetrie-Default Paperclip ungeklärt; im Betrieb per Env abschalten und Egress der VM filtern.
6. [ANNAHME] Wenn die Spikes scheitern, ist D1 (Trinity) nur mit Dienste-Gate-Ausnahme (ADR) oder Reduktion möglich; Alternative ist C (Eigenbau schlank) mit Paperclip/Trinity als Muster.

## 11. Empfehlung (Kurzfassung)

[EMPFEHLUNG] **Option D2: Hybrid mit Paperclip als austauschbarer Verwaltungsplattform und ADC-Core (Rust) als Durchsetzungsschicht; dünne Schicht, kein harter Fork, mit Spike-Gate vor Accepted.** Trinity bleibt Muster (Skill-Gate-Hook, Hash-Kette, cap_drop-Härtung) und Fallback-Plattform nur bei Gate-Ausnahme. Eigenbau (C) ist die Rückfalloption, wenn Spikes scheitern. Details, Exit- und Rollback-Kriterien: ADR-0001.
