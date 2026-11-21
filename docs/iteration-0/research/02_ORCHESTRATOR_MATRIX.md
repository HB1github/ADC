# 02 Orchestrator-Matrix + MCP/A2A-Bewertung (Stufe 0b, Punkt 2)

Abrufdatum aller Quellen: 2026-11-20. Alle Versions-/Stern-/Preisangaben sind [VERALTET-RISIKO]. Nur Lesen/Recherche, nichts installiert oder ausgeführt.
Quellen `[Sx]` siehe Abschnitt 9. Referenzdateien lokal: `docs/iteration-0/references/{TRINITY,PAPERCLIP}_{FIRST_LOOK,TEST}.md` (Kürzel `[TRI-FL]`, `[TRI-T]`, `[PAP-FL]`, `[PAP-T]`).

## 1. Ziel & Abgrenzung

- [FAKT] Bewertet werden neun Kandidaten als "Orchestrator" im weiten Sinn: wer steuert Agentenläufe, Zustand, Wiederanlauf, Tool-/Modellzugriff. Die Kandidaten liegen auf **verschiedenen Ebenen** (Bibliothek, Managed-Cloud, Modell-Host, CLI-Agent, Plattform). Die Matrix ist daher eine Fähigkeitsmatrix, kein Ranking gleichartiger Produkte.
- [FAKT] Ollama ist ein Modell-Host (MIT, v0.40.16, Release 2026-11-09 [S12]), kein Orchestrator. "Lokales Ollama + eigene Rust-/Python-Control-Plane" bedeutet: Ollama liefert nur Inferenz (Tier 0), die Orchestrierung wäre Eigenbau.
- Nicht Teil dieser Datei: Adopt/Fork/Build Trinity vs. Paperclip (ADR 0), Modell-/Routing-Matrix (Punkt 3), Prozess-Engine (Punkt 5).
- Hardware-Rahmen: i9-11900F, 31 GB RAM, RTX 3080 10 GB; Ollama auf dem Host, Plattform in QEMU-VM `[hardware_inventory.md]`. [ANNAHME] Orchestrator-Prozesse laufen in der VM und sprechen Ollama per Host-Netz an; 10 GB VRAM begrenzen lokale Tool-Calling-Modelle (Modellwahl in Punkt 3).

## 2. Befunde je Kandidat

### 2.1 Google ADK (OSS)
- [FAKT] Apache-2.0, Python/TypeScript/Go/Java: `adk-python` v2.15.0 (2026-11-19), `adk-go` v2.8.0, `adk-java` v1.15.0, `adk-js` integrations-v2.5.0 (Release-Tags uneinheitlich; JS-Status daher weiter [OFFEN]) [S1].
- [FAKT] Modelle: Gemini, Anthropic, OpenAI, vLLM, LiteLLM, Ollama (über LiteLLM, Provider `ollama_chat`, nicht `ollama`, sonst Endlos-Tool-Loops laut Doku; `OLLAMA_API_BASE` setzen) [S2].
- [FAKT] A2A: eigene Doku-Sektion (Exposing + Consuming, Python/Go/Java/Kotlin-Quickstarts); Empfehlung der Doku: A2A nur für separate Dienste/Teams, lokale Sub-Agents für interne Struktur [S3].
- [FAKT] Crash-Recovery: `ResumabilityConfig(is_resumable=True)` ab Python 1.16, Wiederaufnahme per Invocation-ID; Custom Agents müssen Resume selbst implementieren [S4]. Zusätzlich Temporal-Plugin (Durable Execution, Retries, Human Approvals) [S5]. Sessions: pluggable `SessionService`/`MemoryService` (u. a. Datenbank-Backends, Integrationen für Redis/MongoDB/Spanner im Integrations-Katalog) [S6].
- [FAKT] OpenTelemetry: OTel-GenAI-Semantic-Conventions, OTLP, Spans `invoke_agent` etc., Context-Propagation über Prozessgrenzen (Python ab 1.17, Go 1.0) [S7].
- [FAKT] Deployment lokal (`adk web`, API-Server), Cloud Run, GKE, Agent Runtime [S8].
- [ANNAHME] Gute Bibliothek für Python-Prototypen; keine Org-/Rollen-/Budget-/Approval-Plattform (das ist Control-Plane-Aufgabe). Nicht geprüft: Aufwand für Rust-Integration (kein Rust-ADK; Anbindung nur über HTTP/A2A) [OFFEN].

### 2.2 Gemini Enterprise Agent Platform (Managed Cloud) - getrennt von ADK
- [FAKT] Vertex AI ist in der Agent Platform aufgegangen; Komponenten: Agent Runtime, Memory Bank, Agent Sessions, Agent Registry, Agent Identity, Agent Gateway (Model Armor), Observability/Evaluation/Optimizer; Zugriff auf >200 Modelle inkl. Claude [S9].
- [FAKT] Agent Runtime: Python und Go-ADK-Deployments; kostenpflichtig oberhalb eines No-Cost-Tiers [S8]. Konkrete Preise [OFFEN] (Preisseite überschreitet Abruflimit; nur Preisseite-Link bestätigt).
- [FAKT] Datenresidenz (at rest) für Agent Runtime, Sessions, Memory Bank, Code Execution; VPC-SC und CMEK unterstützt; CMEK bei deployten Runtimes nur auf Single-Region-Endpoints, nicht auf `us`/`eu`-Multiregion [S10]. Der `eu`-Multiregion-Endpoint deckt nur EU-Mitgliedstaaten ab; `global`-Endpoints: Verarbeitung "in any Google Cloud location", keine Residenzgarantie [S11].
- [FAKT] A2A: Runtime-Guide "Use an Agent2Agent agent" vorhanden; Umfang nicht weiter beschrieben [S10].
- [ANNAHME] Vorteile: Managed Durable-Betrieb, Identität, Registry. Nachteil für ADC: Daten verlassen die lokale Kontrolle; Lock-in an GCP-Dienste (Memory Bank, Sessions, Registry, Identity proprietär). Für `Confidential` und höher gesperrt (Zielbild: nichts ab `Confidential` verlässt das System ohne Freigabe).
- [OFFEN] Auftragsverarbeitungsvertrag/SCC/Drittlandtransfer-Bewertung (DSGVO), tatsächliche Preise, EU-Regionenliste der Agent Runtime.

### 2.3 Lokales Ollama + eigene Control-Plane (Rust/Python)
- [FAKT] Ollama MIT, sehr aktiv [S12]. Codex (`--oss`, `oss_provider="ollama"`) [S13], OpenCode (automatische Ollama-Erkennung) [S14] und ADK (via LiteLLM) [S2] sprechen Ollama an.
- [ANNAHME] Eigenbau-Control-Plane bringt volle lokale Kontrolle und perfekten Datenklassen-Zuschnitt, kostet aber Entwicklungszeit für Scheduler, Wiederanlauf, Approval, Audit, Sandbox (alles Bausteine, die Trinity/Paperclip teils liefern, s. 2.8/2.9). Reiner Eigenbau widerspricht dem Leitprinzip "Vorbilder statt Neuerfindung" ohne ADR-Begründung.
- [EMPFEHLUNG] Nur die **dünne Kernschicht** selbst bauen (Policy/Datenklasse/Audit/Budget/Ereignisvertrag, siehe Abschnitt 6) und Ausführung an austauschbare Adapter delegieren.

### 2.4 Claude Code
- [FAKT] Proprietär (GitHub-API: keine SPDX-Lizenz; Nutzung nach Anthropic-Bedingungen), v2.1.329 (2026-11-19) [S15]. Training: Commercial-Konten (Team/Enterprise/API) nicht für Training; Standard-Retention 30 Tage, ZDR nur für qualifizierte Enterprise-Konten; lokale Transkripte im Klartext unter `~/.claude/projects/` (30 Tage Default) [S16].
- [FAKT] OpenTelemetry: Metriken (OTLP/Prometheus), Logs/Events (u. a. `tool_result`, `api_request`), Traces nur Beta (`CLAUDE_CODE_ENHANCED_TELEMETRY_BETA=1`); Prompt-/Antwortinhalte standardmäßig geschwärzt [S17].
- [FAKT] Telemetrie/Fehlerberichte/`/feedback` sind bei Drittanbieter-Provider (Bedrock, Google Agent Platform, Foundry) standardmäßig aus; bei Anthropic-API standardmäßig an (`DISABLE_TELEMETRY=1` nötig); WebFetch-Safety-Check sendet Hostnamen an `api.anthropic.com` unabhängig davon [S16].
- [FAKT] Transkripte für Session-Resume lokal gespeichert [S16]. Agent-Server-Betrieb in Trinity und Paperclip als Adapter/Runtime vorhanden [TRI-FL][PAP-FL].
- [OFFEN] A2A-Unterstützung (nicht belegt), Betrieb gegen lokales Ollama (nicht belegt, daher nicht annehmen), Rust-SDK.

### 2.5 Codex CLI
- [FAKT] Apache-2.0, Rust-Kern (`codex-rs`), v0.171.0 (rust-v0.171.0, 2026-11-20) [S13].
- [FAKT] OTel: opt-in über `[otel]` (Exporter `otlp-http`/`otlp-grpc`), `log_user_prompt=false` Default, Admin-Erzwingung via `requirements.toml`; Analytics separat abschaltbar [S13b].
- [FAKT] Lokale Modelle: `--oss`, `oss_provider = "ollama"|"lmstudio"`, eigene `[model_providers.<id>]` mit `base_url` [S13b]. Sandbox/Approvals dokumentiert (Details auf externer Seite, hier nicht gelesen [OFFEN]). `codex exec` = nicht-interaktiv [S13b]. Es gibt `app-server*`-Crates im Repo (Protokoll für Client-Integration, Inhalt nicht geprüft [OFFEN]) [S13].
- [OFFEN] A2A, native Crash-Recovery über Session-Resume (nicht verifiziert).

### 2.6 DeepSeek Harness (`dsh`)
- [FAKT] MIT, `deepseek-ai/deepseek-harness`, angelegt 2026-08-13, Developer Preview, README: "THERE WILL BE COMPATIBILITY-BREAKING CHANGES"; SAFETY.md: "has not undergone a security audit and must not be treated as secure or production-ready" [S18]. Sternzahl der API (284.676) wirkt für das Alter ungewöhnlich hoch [OFFEN/Plausibilität, nicht übernehmen].
- [FAKT] Paketstruktur (Repo-Tree): `packages/{mcp,acp,sandbox,schedule,jobs,session,subagent,telemetry,llm,credentials,...}`; kein `a2a`-Paket gefunden [S18]. Telemetrie-Paket beschreibt "product analytics and feedback-authorized Session uploads" mit `otel`-Transport; ob ein frei konfigurierbarer OTLP-Export an eigene Collector möglich ist, ist [OFFEN] [S18].
- [FAKT] Sandbox: `read-only` / `workspace-write` / `danger-full-access`, "same-world only: shares host kernel and filesystem" [S18].
- [EMPFEHLUNG] Nur Muster (Plugin-Architektur, ACP/MCP-Pakete) und Beobachtung; nicht als Fundament (Preview, Breaking Changes, nicht auditiert). Passt zur Vorabeinstufung im Master-Prompt.

### 2.7 OpenCode
- [FAKT] MIT, `anomalyco/opencode` (früher `sst/opencode`, Redirect bestätigt), v1.19.6 (2026-11-17) [S14]. Provider inkl. automatischer Erkennung von Ollama/LM Studio/vLLM; MCP-Client inkl. OAuth; `opencode acp` (Agent Client Protocol, **nicht** A2A); Server-Modus (`--server`, geteilter Hintergrundserver mit Sessions in SQLite), Plugin-/SDK-Doku [S14].
- [FAKT] Das frühere Experiment `openTelemetry` ist in V1-Migration als entfernt gelistet; ein nativer OTel-Export ist daher nicht belegt [OFFEN] [S14].
- [OFFEN] A2A, Crash-Recovery über Neustart des Servers (Sessions persistent, Wiederaufnahme laufender Läufe unklar).
- [ANNAHME] Sinnvoll als provider-agnostischer Coding-Worker mit Ollama + OpenRouter-Zugang hinter einem Adapter.

### 2.8 Trinity (Plattform)
- [FAKT] Apache-2.0, OSS-Edition 1.0.5; Enterprise-Module in privatem Repo (SSO/OIDC, 2FA, erweitertes RBAC, Credential-Vault, A2A-Management, Compliance-Suite) [TRI-FL §6].
- [FAKT] Runtimes Claude Code, Codex, Gemini CLI; je Agent ein Docker-Container; Scheduler, Idempotency-Keys, Canary; Postgres 16 + Redis; OTel-Collector + Vector; Audit mit opt-in SHA-256-Hash-Kette; getestet lauffähig ohne Cloud, `edition: oss` [TRI-FL][TRI-T].
- [FAKT] A2A: Agent-zu-Agent über MCP mit Edge-Berechtigungen; "A2A-Management" ist Enterprise; OSS-A2A-Umfang [OFFEN] [TRI-FL]. Lokale Modelle/Ollama nicht belegt; keine GPU-Nutzung [TRI-FL].
- [FAKT] Befunde Test: Docker-Socket im Backend (Host-Root-äquivalent), offener Agent-Egress, sudo im Agent, Default-`.env` sendet Telemetrie/Intake nach außen (muss abgeschaltet werden), Platform ca. 1,5 GiB RAM im Ruhezustand [TRI-T].

### 2.9 Paperclip (Plattform)
- [FAKT] MIT, Node 24 + Postgres (embedded oder extern), Adapter: claude/codex/cursor/gemini/opencode/hermes/http/process u. a.; Heartbeat-Scheduling, Approvals, Budgets je Agent, Multi-Company [PAP-FL].
- [FAKT] Start stabil (~20 s, "startup recovery passes complete", 498 Migrationen); Approval-Spoofing serverseitig abgewehrt; Agent-Keys eng limitiert [PAP-T].
- [FAKT] Schwächen: `process`-/lokale Adapter ohne Sandbox mit vollen User-Rechten, `dangerouslySkipPermissions` Default true (Claude-Adapter), Audit-Log nicht manipulationsgeschützt (DB-Superuser konnte ändern/löschen), mehrere Advisories (u. a. kritisch GHSA-x8hx-rhr2-9rf7, DNS-Rebinding, ohne Patch-Versionsangabe) [PAP-FL][PAP-T].
- [FAKT] OTel nur "teilweise" (`agent-observability.md`, Details [OFFEN]); A2A: nicht belegt; Ollama: kein First-Class, über opencode/process-Adapter [OFFEN] [PAP-FL].

## 3. Bewertungsmatrix

Skala: ++ sehr gut / + gut / o neutral / - schwach / -- ungeeignet / ? [OFFEN]. Bewertung ist [ANNAHME]-basiert auf den Befunden oben; Zellen mit "?" nicht belegt.

| Kriterium | ADK (OSS) | Agent Platform (Cloud) | Ollama + Eigen-CP | Claude Code | Codex CLI | DeepSeek Harness | OpenCode | Trinity (OSS) | Paperclip |
|---|---|---|---|---|---|---|---|---|---|
| Ebene | Bibliothek | Managed Runtime | Modell-Host + Eigenbau | CLI-Agent | CLI-Agent | CLI/Web-Harness | CLI-Agent + Server | Plattform | Plattform |
| Connectoren (MCP/Tools) | + (MCP, viele Integrationen [S6]) | ++ (Registry/Gateway, Katalog) | o (was man baut) | ++ (MCP) | + (MCP) | + (`packages/mcp`) | + (MCP + OAuth) | + (eigener MCP-Server) | + (`packages/mcp-server`, Adapter) |
| Kosten | ++ (Lizenz frei; Modellkosten) | - (pay-per-use, Preise [OFFEN]) | + (nur Entwicklung + Strom) | o (Abo/API) | o (Abo/API) | + (Lizenz frei; Modell-API) | + (Lizenz frei) | + (Lizenz frei, Enterprise-Preise [OFFEN]) | + (Lizenz frei) |
| DSGVO & Residenz | + (lokal betreibbar; Modellwahl entscheidet) | o (EU-Residenz at rest möglich, Verarbeitung je Endpoint; AVV/Drittland [OFFEN]) | ++ (alles lokal) | o (US-Anbieter; ZDR nur Enterprise; Telemetrie-Opt-out nötig) | o (OpenAI-Cloud oder lokal via `--oss`) | - (Preview, nicht auditiert; DeepSeek-Telemetrie-Pfad [OFFEN]) | + (lokal mit Ollama; Cloud-Provider optional) | + (self-hosted; Default-`.env` sendet nach außen, abschaltbar) | + (self-hosted; Telemetrie per Env abschaltbar) |
| Lock-in | + (Apache, Austausch möglich; Agent-Platform-Pfad optional) | -- (GCP-Dienste proprietär) | ++ (kein Lock-in) | - (proprietär, Anthropic) | + (Apache, Provider wählbar) | + (MIT; Preview-Instabilität) | ++ (MIT, provider-agnostisch) | o (Apache; Open-Core-Grenze) | + (MIT) |
| A2A | + (Exposing/Consuming dokumentiert) | + (Runtime-Guide) | ? (selbst bauen mit `a2a-rs`) | ? | ? | - (kein Paket gefunden) | ? (ACP, nicht A2A) | o (MCP-basiert; A2A-Management Enterprise) | ? |
| Crash-Recovery | + (Resume ab 1.16; Temporal-Plugin) | + (Managed; Details [OFFEN]) | o (selbst bauen; Postgres-Zustand + Idempotenz) | o (lokale Transkripte/Resume) | ? | o (`session`/`jobs`-Pakete, Verhalten [OFFEN]) | o (persistente Sessions, Run-Recovery [OFFEN]) | + (Scheduler, Idempotency, Canary) | + (Startup-Recovery, Heartbeat-Runs) |
| OpenTelemetry | ++ (GenAI-Semconv, OTLP) | + (eigene Observability/Cloud Trace) | + (selbst; `tracing`-Crate/OTel SDK) | + (Metriken/Logs, Traces Beta) | + (opt-in OTLP) | ? | - (nativ nicht belegt) | + (OTel-Collector + Vector) | o (teilweise) |
| Lokale Kontrolle | ++ | -- | ++ | + (Client lokal, Modell remote) | ++ (mit `--oss`) / + | + (lokal, aber Sandbox "same-world") | ++ | + (Docker-Socket-Risiko) | + (Host-Ausführung ohne Sandbox default) |
| Erweiterbarkeit | ++ (Code-first, Plugins, Callbacks) | + (Managed-Grenzen) | ++ | + (Hooks, MCP, Skills) | + (Hooks, MCP, Skills) | ++ (everything-is-a-plugin) | ++ (Plugins, SDK, Server) | + (Extend nötig, Enterprise eng verzahnt) | + (Adapter, Plugins) |
| Reife | + (v2.x, 22k Sterne) | o (neu, 22.04.2026) | - (existiert nicht) | ++ | + (v0.171) | -- (Preview) | + (v1.x) | o (1.0.5, ~11 Contributors) | o (Kalenderversion, viele Advisories) |

Sterne/Versionen aus [S1][S13][S14][S15][S18] bzw. [TRI-FL][PAP-FL]; alle [VERALTET-RISIKO].

## 4. Vergleichstabelle Pflichtkriterien (Entscheidungssicht)

| Option | Kosten | Sicherheit | DSGVO | Wartung | Lock-in | Skalierbarkeit | Time-to-Value |
|---|---|---|---|---|---|---|---|
| ADK als Bibliothek in Python-Worker | niedrig | mittel (Sandbox selbst) | gut (lokal) | mittel (schnelle Releases) | niedrig | gut | mittel |
| Agent Platform (Managed) | mittel-hoch | gut (VPC-SC/CMEK) | nur `Public`/`Internal`, AVV offen | niedrig (Google) | hoch | sehr gut | schnell |
| Eigene CP + Ollama, keine Vorbilder | niedrig bar, hoch an Zeit | selbst verantwortlich | sehr gut | hoch (alles selbst) | keiner | selbst | langsam |
| CLI-Agenten (Claude Code/Codex/OpenCode) als Worker | Abo/API | Sandbox nötig | je Provider | niedrig (extern) | niedrig-mittel | mittel | schnell |
| Trinity/Paperclip als Plattform | niedrig | Härtung nötig (s. Befunde) | gut (self-hosted) | mittel-hoch (hohe Änderungsrate) | niedrig-mittel | mittel | schnell |
| DeepSeek Harness | niedrig | unauditiert | offen | hoch (Breaking Changes) | niedrig | ? | mittel |

## 5. MCP-Spec und A2A v1.0 für den ADR "MCP vs A2A vs eigene Event-Verträge"

### 5.1 MCP (Stand Spec `2026-07-28`)
- [FAKT] Neueste Spec-Revision `2026-07-28` (Release 2026-07-28; Vorgänger `2025-11-25`) [S19]. Wesentliche Änderungen: zustandslos (kein `initialize`-Handshake, keine `Mcp-Session-Id`, Protokollversion/Capabilities pro Request in `_meta`), `server/discover`, `subscriptions/listen`, SSE-Resumability entfernt (unterbrochener Stream verliert den Request, Client MUSS neu senden), Tasks als offizielle Extension `io.modelcontextprotocol/tasks` (Polling `tasks/get`), Multi Round-Trip Requests für Sampling/Elicitation, Pflichtfeld `resultType`, `ttlMs`/`cacheScope` für List-Ergebnisse [S19].
- [FAKT] Spec dokumentiert OTel-Trace-Context-Konventionen für `_meta` (`traceparent`, `tracestate`, `baggage`) [S19]. Transports: stdio und Streamable HTTP [S19].
- [FAKT] Lizenz: Übergang MIT zu Apache-2.0 (Spezifikation neuer Beiträge Apache-2.0) [S19]. Offizielles Rust-SDK `modelcontextprotocol/rust-sdk` (`rmcp-v3.11.0`, Lizenzdatei = Übergangstext, GitHub zeigt NOASSERTION) [S20].
- [FAKT] Praktische Folgen: Zustandslosigkeit passt zu horizontaler Skalierung; **Abgebrochene Streams werden nicht wieder aufgenommen** - Wiederanlauf/Idempotenz muss ADC selbst liefern (Idempotency-Key im Tool-Argument).
- [ANNAHME] Client-Bibliotheken (Claude Code, Codex, OpenCode, ADK) unterstützen nicht alle sofort Spec `2026-07-28`; Kompatibilität je Client vor Festlegung prüfen [OFFEN].

### 5.2 A2A v1.0
- [FAKT] A2A v1.0.0 (2026-03-12), v1.0.1 (2026-05-28), Apache-2.0, Linux Foundation; SDKs `a2a-python`, `a2a-js`, `a2a-go`, `a2a-java`, `a2a-dotnet` und `a2a-rs` (Apache-2.0, 116 Sterne [VERALTET-RISIKO]) in `github.com/a2aproject` [S21][S22].
- [FAKT] v1.0: `a2a.proto` als normative Quelle, drei Bindings (JSON-RPC, gRPC, REST) mit Äquivalenz, Agent-Card-Signaturen (JWS + JSON-Kanonisierung), mTLS und OAuth-Device-Code/PKCE, Multi-Tenancy, `ListTasks` mit Cursor-Pagination; Breaking Changes ggü. 0.3 (Enum-Schreibweise, Wegfall `kind`) [S23].
- [FAKT] Task-Lebenszyklus: stateless `Message` oder stateful `Task` mit Zuständen u. a. `input-required`, `auth-required` (interrupted) und `completed`/`canceled`/`rejected`/`failed` (terminal); Tasks nach Terminalzustand unveränderlich [S24].
- [FAKT] Selbstdarstellung: MCP = vertikal (Agent <-> Tool), A2A = horizontal (Agent <-> Agent, auch organisationsübergreifend), komplementär [S25].

### 5.3 Überschneidungen und Lücken
- [FAKT] Beide führen Task-/Statuskonzepte (MCP-Tasks-Extension, A2A-`Task`). Für ADC-Interna doppelt: [EMPFEHLUNG] **ein** internes Task-/Ereignismodell (eigener Vertrag), MCP-Tasks und A2A-Tasks nur an den Rändern abbilden.
- [FAKT] Keiner der Standards definiert Datenklassen, Budgets, HITL-Freigabe-Tokens, Audit-Kette oder Kill-Switch. Das sind ADC-Kernpflichten (Zielbild) und gehören in eigene Verträge.
- [FAKT] Beide Standards haben hohe Änderungsrate (MCP drei Revisionen in 2025/26; A2A 0.3 -> 1.0 mit Breaking Changes). [EMPFEHLUNG] Anti-Corruption-Layer: Spec-Version nie in Domänenmodell durchreichen.

### 5.4 ADR-Entwurf (Hakan)

**ADR-0002: MCP vs A2A vs eigene Event-Verträge** - Status `proposed` · Verantwortlicher: Hakan · Review-Datum: 2027-02-20 (3 Monate) [ANNAHME]

- **Kontext:** ADC braucht Agent-Tool-Zugriff (Linear, GitHub, Nextcloud, Obsidian, eigene Tools), Agent-Agent-Delegation, und unveränderliche Fachereignisse (Audit, HITL, Budget). Rust-Sicherheitskern + Python-Prototypen; MVP max. 3 neue Dienste.
- **Optionen:**
  - A) Nur MCP (Agent-zu-Agent als Tool `delegate_to_agent`).
  - B) MCP für Tools + A2A für alle Agent-zu-Agent-Kommunikation, auch intern.
  - C) MCP für Tools + **eigene schlanke Event-/Command-Verträge intern** (JSON Schema/Protobuf, W3C-`traceparent`), A2A nur als optionaler Gateway-Adapter für externe Agenten.
  - D) Rein eigene Verträge, kein MCP/A2A.
- **Entscheidung (Empfehlung):** **C.** MCP als Standardschnittstelle für Werkzeuge, weil alle Kandidaten es sprechen [S2][S13][S14][S17][S18]. Intern eigener Vertrag für `TaskAssigned`, `ApprovalRequested/Granted`, `BudgetDebited`, `AuditEvent` mit `role_id`, Datenklasse, `traceparent`, Idempotency-Key. A2A-Adapter erst, wenn ein externer Agent angebunden werden muss (Trinity-A2A ist ohnehin Enterprise [TRI-FL]; ADK hat Consumer/Exposer [S3]).
- **Begründung gegen A/B/D:** A vermischt Delegation mit Tool-Semantik und lässt Approval/Audit außen vor. B bringt interne Protokoll-Komplexität (Agent Cards, Signaturen, Bindings) ohne Nutzen im MVP; "A2A nur für separate Dienste/Teams" sagt auch die ADK-Doku [S3]. D verliert die Ökosystem-Konnektoren.
- **Konsequenzen:** (+) Stabiler Kern, Spec-Churn nur im Adapter, Audit-Vertrag unter eigener Kontrolle. (-) Eigener Vertrag muss gepflegt und versioniert werden; zwei Abbildungen (MCP-Tasks, A2A-Task) im Adapter. Idempotenz wegen fehlender MCP-Stream-Resumability zwingend. Sicherheit: MCP-Server pro Agent mit minimalen Scopes, Attribution je Agent-Actor statt geteiltem User-Token (Linear-Prüfung in Punkt 4).
- **Offen:** Client-Support für MCP `2026-07-28` je Runtime; A2A-OSS-Umfang in Trinity; Rust-Reife `a2a-rs` und `rmcp` für Produktionspfad.

## 6. Empfehlung: abstrahierte Control Plane mit austauschbarer Orchestrierungs-/Modellschicht

[EMPFEHLUNG] (Standard = sicherste, einfachste, reversibelste Option):

```mermaid
flowchart TB
  H[Hakan / HITL-Inbox] --> CP
  subgraph CP[ADC Control Plane - eigene dünne Kernschicht]
    POL[Policy + Datenklassen] --- BUD[Budget/Kosten] --- AUD[Audit-Kette + Signatur]
    EV[Event-Vertrag: Task, Approval, Audit, traceparent]
  end
  CP --> OP[OrchestratorPort]
  CP --> MP[ModelPort - OpenAI-kompatibel via LiteLLM/Router]
  OP --> A1[Adapter: CLI-Worker in Sandbox - Claude Code / Codex / OpenCode]
  OP --> A2[Adapter: ADK-Worker Python]
  OP --> A3[Adapter: Trinity oder Paperclip - ADR 0]
  OP -.nur Public/Internal, später.-> A4[Adapter: Agent Platform]
  OP -.Beobachtung.-> A5[DeepSeek Harness]
  MP --> M0[Tier 0: Ollama lokal]
  MP --> M1[Tier 1/2: OpenRouter u. a., nur freigegebene Datenklassen]
  CP --> MCP[MCP-Server/Tools]
  CP -.optional.-> A2A[A2A-Gateway extern]
  CP --> OTEL[OTel Collector]
```

1. **Kernschicht (Build, schlank, Rust bzw. Python-Prototyp mit Migrationspfad):** Policy/Datenklassen-Gate, Budgets, Audit-Kette, Event-Vertrag, Kill-Switch. Das ist ADCs Alleinstellung; Vorbilder liefern es nicht oder nur kommerziell/ungehärtet [TRI-T][PAP-T].
2. **OrchestratorPort (Interface):** `start_run`, `resume_run`, `cancel_run`, `stream_events`; jeder Adapter muss Idempotency-Key, `traceparent` und Datenklasse akzeptieren. Adapter in MVP-Reihenfolge: (1) CLI-Worker Claude Code/Codex/OpenCode in Container/VM-Sandbox, (2) ADK-Worker für Python-Workflows, (3) Plattform-Adapter gemäß ADR 0 (Trinity/Paperclip). Agent Platform nur als später prüfbarer Adapter für `Public`/`Internal`.
3. **ModelPort:** ausschließlich OpenAI-kompatible Endpunkte (Ollama, LiteLLM/OpenRouter); Datenklassen-Routing in der Control Plane, nicht in Worker-Konfiguration. Codex (`model_providers`), OpenCode, ADK (LiteLLM) lassen sich darauf zeigen [S2][S13b][S14]; Claude-Code-Anbindung an Nicht-Anthropic-Endpunkte [OFFEN].
4. **Observability:** OTel als gemeinsamer Nenner (ADK, Claude Code, Codex nativ; Trinity Collector); eigener Collector; Prompt-Inhalte nur für `Public` loggen (Standard geschwärzt bei Claude Code/Codex [S17][S13b]).
5. **Sicherheitsvorgaben je Adapter:** Sandbox (rootless Podman/MicroVM), Egress-Allowlist, keine Host-Credentials in Worker, Telemetrie-Opt-out (`DISABLE_TELEMETRY`, `DO_NOT_TRACK`, Trinity-`.env`-Flags) [S16][TRI-T].
6. **Einfachheits-Gate (max. 3 neue Dienste im MVP):** [ANNAHME] (1) Control-Plane-Dienst inkl. Audit, (2) Ollama (Host), (3) PostgreSQL; Redis/Queue/OTel-Collector/Plattform-Adapter nur nach ADR. Ob Trinity/Paperclip als Dienst zählt, entscheidet ADR 0.

**Entscheidungsvorschlag:** Hybrid gemäß Optionen D (ADR 0) und obiger Abstraktion; **Gemini Agent Platform und DeepSeek Harness nicht im MVP**; Eigenbau-Orchestrator nur als dünner Kern, nicht als Ersatz für Scheduler/Worker-Runtimes.

### ADR-Kopf
**ADR-0003: Orchestrierung hinter austauschbarem OrchestratorPort/ModelPort** · Status `proposed` · Verantwortlicher: Hakan · Review-Datum: 2027-02-20 [ANNAHME]
- Kontext: Abschnitte 1-4. Optionen: (A) an einen Orchestrator binden (ADK/Trinity/Paperclip/Claude Code), (B) Managed Cloud, (C) Eigenbau komplett, (D) dünne Control Plane + Adapter. Entscheidung: D. Konsequenzen: Adapter-Pflege, Zusatzschicht (Latenz/Komplexität), dafür Reversibilität und Datenklassen-Durchsetzung zentral; Lock-in minimal. Offene Punkte: Abschnitt 8.

## 7. Risiken
- [FAKT] Trinity/Paperclip/ADK/OpenCode/Codex ändern sich im Wochentakt ([TRI-FL][PAP-FL][S1][S13][S14]): Adapter-Tests (Contract-Tests) in CI nötig.
- [FAKT] Paperclip-Default-Adapter ohne Sandbox und Trinity mit Docker-Socket: Plattform-Adapter nur in VM mit zusätzlichen Egress-/Rechte-Grenzen [PAP-T][TRI-T].
- [ANNAHME] Prompt-Injection über MCP-Tool-Ergebnisse bleibt ein Risiko in jedem Kandidaten (OWASP Agentic Top 10, Mapping in Punkt 6).
- [FAKT] Claude Code/Anthropic: Standardtelemetrie bei Direkt-API aktiv, Transkripte lokal im Klartext [S16] - bei `Confidential`+ nicht verwenden ohne Freigabe.

## 8. [OFFEN] (für spätere Verifikation)
1. Agent-Platform-Preise, EU-Regionenliste, AVV/Drittland-Bewertung.
2. A2A-Unterstützung von Claude Code, Codex, OpenCode, Paperclip; OSS-A2A-Umfang Trinity.
3. Client-Support für MCP-Spec `2026-07-28` (Claude Code, Codex, OpenCode, ADK).
4. Claude Code gegen lokales Ollama/Router; Codex-Sandbox-Details; OpenCode-OTel und Run-Recovery; DSH-OTel-Konfigurierbarkeit und Datenfluss zu DeepSeek.
5. ADK-TypeScript-Stabilitätsstatus (Release-Tags uneinheitlich).
6. Rust-Reife `rmcp`/`a2a-rs` für Produktion (Audit, Lizenzdatei NOASSERTION bei `rmcp` wegen MIT-Apache-Übergang).
7. Messung Resume-Verhalten (ADK Resume, Paperclip Heartbeat-Recovery, Trinity Scheduler) per Kill-Test in Sandbox-VM (nach Freigabe).

## 9. Quellenliste (alle abgerufen 2026-11-20)
- [S1] https://github.com/google/adk-python , https://github.com/google/adk-js , https://github.com/google/adk-go , https://github.com/google/adk-java (GitHub-API: Lizenz, Releases, Push)
- [S2] https://github.com/google/adk-docs/blob/main/docs/agents/models/ollama.md (Doku-Repo; Site jetzt unter adk.dev)
- [S3] https://github.com/google/adk-docs/blob/main/docs/a2a/intro.md
- [S4] https://github.com/google/adk-docs/blob/main/docs/runtime/resume.md
- [S5] https://github.com/google/adk-docs/blob/main/docs/integrations/temporal.md
- [S6] https://github.com/google/adk-docs/blob/main/docs/sessions/index.md , https://github.com/google/adk-docs/tree/main/docs/integrations
- [S7] https://github.com/google/adk-docs/blob/main/docs/observability/traces.md ; OTel GenAI Agent Spans: https://github.com/open-telemetry/semantic-conventions/blob/main/docs/gen-ai/gen-ai-agent-spans.md
- [S8] https://github.com/google/adk-docs/blob/main/docs/deploy/agent-runtime/index.md
- [S9] https://cloud.google.com/blog/products/ai-machine-learning/introducing-gemini-enterprise-agent-platform
- [S10] https://docs.cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview
- [S11] https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/data-residency
- [S12] https://github.com/ollama/ollama (API)
- [S13] https://github.com/openai/codex (API, Repo-Tree); [S13b] https://learn.chatgpt.com/docs/config-file/config-advanced (Redirect von developers.openai.com/codex/config-advanced)
- [S14] https://github.com/anomalyco/opencode (Docs unter `services/site/src/docs/content/`: `cli/index.mdx`, `cli/acp.mdx`, `mcp-servers.mdx`, `models.mdx`, `migrate-v1.mdx`)
- [S15] https://github.com/anthropics/claude-code (API)
- [S16] https://code.claude.com/docs/en/data-usage
- [S17] https://code.claude.com/docs/en/monitoring-usage
- [S18] https://github.com/deepseek-ai/deepseek-harness (README, SAFETY.md, Repo-Tree `packages/*`)
- [S19] https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/changelog.mdx ; Spec-Seite https://modelcontextprotocol.io/specification/2026-07-28 [nur über Repo-Pfad verifiziert, Domain-Auflösung [OFFEN]]
- [S20] https://github.com/modelcontextprotocol/rust-sdk
- [S21] https://github.com/a2aproject/A2A (Releases v1.0.0/v1.0.1) ; https://a2a-protocol.org/latest/specification/ (aus Master-Prompt, hier nicht neu abgerufen [OFFEN])
- [S22] https://github.com/a2aproject/a2a-rs und Org-Repos `a2a-python|js|go|java|dotnet`
- [S23] https://github.com/a2aproject/A2A/blob/main/docs/whats-new-v1.md
- [S24] https://github.com/a2aproject/A2A/blob/main/docs/topics/life-of-a-task.md
- [S25] https://github.com/a2aproject/A2A/blob/main/docs/topics/a2a-and-mcp.md
- Lokal: `docs/iteration-0/references/TRINITY_FIRST_LOOK.md`, `TRINITY_TEST.md`, `PAPERCLIP_FIRST_LOOK.md`, `PAPERCLIP_TEST.md`, `docs/iteration-0/hardware_inventory.md`
