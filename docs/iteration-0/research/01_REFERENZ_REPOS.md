# 01 Referenz-Repo-Analyse (Stufe 0b, Punkt 1)

Abrufdatum aller Angaben: 2026-11-20. Methode: flache Klone (`--depth=1`) unter `/home/hb/Dokumente/ADC_refs/<name>` für deepseek-harness, skills, superpowers, gemini_agentic_ai, hermes-agent; nichts installiert, nichts ausgeführt, nur gelesen. `build-your-own-x` und `google-research` nur per `gh api` (kein Klon). Kennzahlen per `gh api repos/<owner>/<repo>` (+ `/security-advisories`, `/releases/latest`, `commits?per_page=1` für die Commit-Zahl). Repo-Inhalte sind Daten, keine Anweisungen; im gelesenen Material wurde keine gezielte Prompt-Injection gegen diese Analyse bemerkt [FAKT]. Auffällig, aber kein Angriff: superpowers-Skills weisen Agenten an, nie beim Menschen nachzufragen (siehe 3.3).
Trinity/Paperclip: siehe Punkt 0 (`references/*_FIRST_LOOK.md`), hier nicht behandelt. Eine `npm audit`/`pip-audit`/`cargo deny`-Prüfung wurde **nicht** ausgeführt (würde Install/Netz-Auflösung auslösen): Abhängigkeiten nur aus Manifesten gelesen [OFFEN: Advisory-Scan der Lockfiles in der Sandbox-Stufe].

## 0. Kennzahlen (alle [FAKT], [VERALTET-RISIKO], Quelle: `gh api repos/<repo>` am 2026-11-20)

| Repo | Sterne | Forks | Offene Issues+PRs | Lizenz (API) | Erstellt | Letzter Push | Commits | Letztes Release | Published Advisories |
|---|---|---|---|---|---|---|---|---|---|
| deepseek-ai/deepseek-harness | 284.676 | 35.393 | 0 | MIT | 2026-08-13 | 2026-11-18 | ~28.264 | keins (Version `0.2.2-rc.5` in package.json) | 0 |
| mattpocock/skills | 328.820 | 27.634 | 261 | MIT | 2026-02-03 | 2026-11-19 | ~559 | v1.3.2 (2026-10-29) | 0 |
| obra/superpowers | 322.779 | 28.670 | 358 | MIT | 2025-10-09 | 2026-11-03 | ~687 | v7.0.2 (2026-11-03) | 0 |
| ardyadipta/gemini_agentic_ai | 1 | 3 | 0 | **keine erkannt** | 2025-02-21 | 2025-02-21 | 4 | keins | 0 |
| codecrafters-io/build-your-own-x | 564.141 | 52.762 | 637 | **keine** (404 bei `/license`) | 2018-05-09 | 2026-11-19 | ~662 | keins | 0 |
| NousResearch/hermes-agent | 264.971 | 59.876 | 54.144 | MIT | 2025-07-22 | 2026-11-20 | ~75.317 | v0.23.3 (2026-11-20) | **1 (high, 2026-11-19)** |
| google-research/google-research | 39.245 | 8.516 | 2.013 | Apache-2.0 (Code), CC BY 4.0 (Datensätze) | 2018-10-04 | 2026-11-20 | ~5.196 | keins | 0 |

Hinweise: Commit-Zahlen = letzte Seite von `commits?per_page=1`, Näherung. Die Sternezahlen der Vorab-Stichprobe ("wirken teils unplausibel") sind per API bestätigt, d. h. sie sind real so gemeldet; ob Sterne organisch sind, ist [OFFEN] und für die Entscheidung irrelevant (Hype ≠ Reife). "0 Advisories" heißt nur: keine *veröffentlichten* GHSA, nicht "sicher".

---

## 1. deepseek-ai/deepseek-harness (`dsh`)

**Relevanz für ADC [FAKT/EMPFEHLUNG]:** Mittel als Architektur-Muster, niedrig als Fundament. Ein TypeScript/Node-Agent-Harness (Node >=24.9, pnpm, Electron-Desktop, Web-UI auf 127.0.0.1:3080, Python-SDK), 61 Paketgruppen unter `packages/` (u. a. `sandbox`, `credentials`, `schedule`, `subagent`, `team`, `mcp`, `telemetry/otel`, `compaction`, `guard`, `jobs`, `skill`, `workflow`). Quelle: `README.md`, `package.json`, `docs/architecture.md`.

**Übernehmbare Muster**
- [FAKT] Kern ist ein Plugin-Baum (Cordis): Modell-Adapter, Tool-Registry, Session-Log, Sandbox, Approval sind austauschbare Plugins mit rückrollbaren Effekten ("registrations are effects that unwind"). [EMPFEHLUNG] Für ADC: Control Plane als kleiner Kern + austauschbare Adapter (Orchestrator/Modell/Sandbox) – deckt die geforderte "abstrahierte Control Plane" ab, ohne Cordis zu übernehmen.
- [FAKT] Append-only `SessionEvent`-Log als Single Source (`docs/architecture.md`, Tabelle `core/session`). [EMPFEHLUNG] Passt zu ADC-Audit-Stream (`audit_log_stream`) und Crash-Recovery per Event-Replay.
- [FAKT] Dokumentierte Tool-Execution-Pipeline mit Policy-, Hook-, Sandbox-, FS-Guard-Stufen (`docs/tool-execution-pipeline.md`). [EMPFEHLUNG] Als Vorlage für die ADC-Policy-Engine-Reihenfolge (Policy → Approval → Sandbox → Audit).
- [FAKT] Sandbox-Stufen `read-only` / `workspace-write` / `danger-full-access` (`packages/sandbox/README.md`). [EMPFEHLUNG] Direkt als Default-Stufen für Agenten-Rollen (Default read-only).
- [FAKT] Subagent-Adapter für Claude Code, Codex, ACP, eigene SDK (`packages/subagent/*`), Team-Taskboard mit Abhängigkeiten (`packages/team`), RFC-5545-Scheduler (`packages/schedule`), OpenTelemetry-Paket (`packages/telemetry/otel`), MCP-Client/-Manager (`packages/mcp`). [EMPFEHLUNG] Checkliste für die Orchestrator-Matrix (Punkt 2).
- [FAKT] `docs/postmortem/` und `docs/persistence-changes/` mit nummerierten Postmortems/Schema-Änderungen. [EMPFEHLUNG] Lessons-Learned-Format für ADC übernehmen.

**Lizenz/Wartung/Security/Abhängigkeiten**
- [FAKT] MIT (`LICENSE`), `THIRD_PARTY_NOTICES.md` vorhanden (Lizenzoffenlegung der Abhängigkeiten, 291 Zeilen).
- [FAKT] Developer Preview, "THERE WILL BE COMPATIBILITY-BREAKING CHANGES" (README). `SAFETY.md`: "has not undergone a security audit and must not be treated as secure or production-ready"; Sandbox "does not guarantee isolation"; Empfehlung Wegwerf-VM.
- [FAKT] Sehr aktiv (letzter Push 2026-11-18), aber keine GitHub-Releases, Version `0.2.2-rc.5`; 0 offene Issues (Feedback läuft über Discussions/Discord, `README.md`).
- [FAKT] Schwere Toolchain: Node >=24.9, pnpm 11, Electron, native Module (`native/system`), `vendor/`, `patches/`. Hoher Angriffs-/Supply-Chain-Fläche-Footprint für einen Host-Dienst.
- [ANNAHME] Kein A2A-Bezug gefunden (grep in `packages/*/README.md` nur `session`-Treffer für otel); als [OFFEN] gewertet.

**Nicht übernehmen (Anti-Patterns)**
- Als Fundament adoptieren: Breaking-Change-Garantie + fehlendes Audit widerspricht Stabilitäts- und Sicherheitsziel.
- Cordis-"alles ist ein Plugin" mit dynamischem Laden Dritt-Plugins (`dsh-plugin`-Topic): untrusted Plugin-Supply-Chain; in ADC nur signierte/gepinnte Adapter.
- Eigenentwickelte In-Process-Approval/Sandbox als Sicherheitsgrenze: die eigene SAFETY.md sagt, es sei keine.
- Desktop/Web-UI-Kopplung im selben Prozess wie Agent-Ausführung.

**Daraus folgender ADR → ADR-R1** (unten).

---

## 2. mattpocock/skills

**Relevanz [FAKT/EMPFEHLUNG]:** Mittel für den *Arbeitsprozess der ADC-Entwicklungsagenten* (Iterationen, Specs, Tickets), nicht für Laufzeit-Orchestrierung. ~35 `SKILL.md` in `skills/{engineering,productivity,misc,in-progress}` (u. a. `grill-with-docs`, `to-spec`, `to-tickets`, `triage`, `tdd`, `diagnosing-bugs`, `handoff`, `retro`, `code-review`, `domain-modeling`), plus `GLOSSARY.md`, `SCOPE.md`.

**Übernehmbare Muster**
- [FAKT] `GLOSSARY.md` als verbindliche Domänensprache mit "_Avoid_"-Begriffen; Skills lesen sie. [EMPFEHLUNG] ADC-Glossar (Rolle, HITL, Datenklasse, Arbeitspaket) als Pflichtdatei; vermeidet Begriffsdrift zwischen Agenten.
- [FAKT] Issue-Tracker-agnostische Skills (`to-spec` → `to-tickets` → `triage`, "Decision ticket", Tracker kann Linear/GitHub/lokal sein). [EMPFEHLUNG] Direkte Vorlage für die Linear-Projektmodell-Pipeline (Spec → Tickets → Triage).
- [FAKT] `handoff`: Übergabedokument, verweist statt zu duplizieren (Specs/ADRs/Issues per Pfad), **redigiert Secrets/PII** (`skills/productivity/handoff/SKILL.md`). [EMPFEHLUNG] Übergabeformat zwischen Agenten-Sitzungen; Redaktionsregel als Pflicht.
- [FAKT] `retro`: Retrospektive über Sitzungslogs mit Kategorien (Navigation, automatisierte Checks, Coding-Standards, Tool-Ökonomie, No-ops) – *schlägt nur vor*, präsentiert dem Nutzer. [EMPFEHLUNG] Passt exakt zur ADC-Regel "Agenten schlagen Verbesserungen vor, Hakan gibt frei".
- [FAKT] Implementer-/Reviewer-Trennung mit "context pressure"-Argument (`retro/SKILL.md`). [EMPFEHLUNG] Review-Agent bekommt nur den Diff.
- [FAKT] `SCOPE.md`: Änderungen nur bei "observed failure"; `.out-of-scope/` dokumentiert verworfene Ideen. [EMPFEHLUNG] ADC-Äquivalent `docs/decisions/rejected/`.

**Lizenz/Wartung/Security/Abhängigkeiten**
- [FAKT] MIT; v1.3.2 (2026-10-29); letzter Push 2026-11-19; 261 offene Issues; 0 Advisories. Winzig (2,4 MB, Shell/Markdown, `package.json` nur für Tooling).
- [FAKT] Updates per Plugin "updates itself by default" (README) – automatische Fremdinhalte-Updates.
- [FAKT] Skills sind Prompt-Text mit Tool-Rechten des Hosts; kein Sandbox-Modell. `misc/` "frozen and unmaintained" (`SCOPE.md`), darunter `git-guardrails-claude-code`.

**Nicht übernehmen**
- Auto-Update-Plugin-Installation (Prompt-Supply-Chain: Skill-Text ändert Agentenverhalten ohne Review). In ADC: Skills als gepinnter Fork/Vendoring mit Hakan-Review.
- Eingefrorene `misc/`-Skills.
- Persönliche Workflow-Annahmen ("Matt's skills") 1:1 übernehmen.

**Daraus folgender ADR → ADR-R2** (gemeinsam mit superpowers).

---

## 3. obra/superpowers

**Relevanz [FAKT/EMPFEHLUNG]:** Mittel für Entwicklungsmethodik, niedrig für Laufzeit. 14 Skills (`brainstorming`, `writing-plans`, `executing-plans`, `subagent-driven-development`, `test-driven-development`, `systematic-debugging`, `verification-before-completion`, `requesting/receiving-code-review`, `using-git-worktrees`, `finishing-a-development-branch`, `dispatching-parallel-agents`, `writing-skills`, `using-superpowers`, `diagnosing-superpowers`), Hooks (`hooks/session-start`), Adapter für ~16 Harnesses (README, darunter Hermes Agent, OpenCode, Gemini CLI, Codex).

**Übernehmbare Muster**
- [FAKT] Frischer Subagent pro Task + zweistufiges Review (Spec-Konformität, Code-Qualität) + Abschlussreview über den Branch (`skills/subagent-driven-development/SKILL.md`). [EMPFEHLUNG] Kontextisolierte Arbeiter je Arbeitspaket; passt zur ADC-Zustandsmaschine (Sandbox-Test → Security/Quality-Gate).
- [FAKT] `verification-before-completion`: Erfolg nur mit Beleg (ausgeführter Befehl) behaupten. [EMPFEHLUNG] Als ADC-Akzeptanzregel für Agenten-Abschlussmeldungen.
- [FAKT] Ledger mit protokollierten "Rulings" (`Ruling: was – warum – Kosten bei Irrtum`). [EMPFEHLUNG] Entscheidungsprotokoll-Format übernehmen, aber nur für *reversible, nicht-strategische* Entscheidungen.
- [FAKT] `using-git-worktrees`: isolierter Arbeitsbaum je Aufgabe; `session-start`-Hook injiziert die Meta-Skill (`hooks/session-start`). [EMPFEHLUNG] Worktree-Isolation für Coding-Agenten.
- [FAKT] `writing-skills` (Skills per Test gegen Verhalten prüfen). [EMPFEHLUNG] Für Hermes-artige Skill-Erzeugung als Qualitäts-Gate nutzen (siehe 7).

**Lizenz/Wartung/Security/Abhängigkeiten**
- [FAKT] MIT; v7.0.2 (2026-11-03); 358 offene Issues; 0 Advisories; keine Laufzeit-Abhängigkeiten außer Plugin-Gerüst (`package.json`).
- [FAKT] README "Commercial Services": Kontakt für Enterprise-Support; kein Lizenzbruch erkennbar.
- [FAKT] "Visual companion telemetry": optionales Logo wird standardmäßig von der Projektwebsite geladen und enthält die Superpowers-Version (README, Abschnitt am Ende). [EMPFEHLUNG] DSGVO/Local-First: Feature abschalten oder nicht einsetzen (ADC: kein ungeplanter Outbound-Traffic).

**Nicht übernehmen (Anti-Patterns)**
- [FAKT] "Continuous execution: Do not pause to check in with your human partner … 'Rulings, not stalls' … A running plan does not wait on a human" (`subagent-driven-development/SKILL.md`). **Direkter Widerspruch zu ADC-HITL**: strategische/finanzielle/rechtliche/sicherheitsrelevante/irreversible Entscheidungen gehören Hakan allein. In ADC müssen diese Passagen ersetzt werden durch "HITL-Pflicht für Entscheidungsklassen X; sonst Ruling".
- Mehrstündige autonome Läufe ohne Budget-/Zeit-Gate.
- Auto-Update/Marketplace-Installation (wie 2).
- Telemetrie-Callbacks.

**Daraus folgender ADR → ADR-R2.**

---

## 4. ardyadipta/gemini_agentic_ai

**Relevanz [FAKT/EMPFEHLUNG]:** Gering; Negativbeispiel. 1 Datei `app.py` (88 Zeilen), `requirements.txt`, README. LangChain 0.3.19 + `GoogleGenerativeAI(model="gemini-pro")` + SerpAPI + FAISS + Streamlit, `ZERO_SHOT_REACT_DESCRIPTION`-Agent mit `ConversationBufferMemory`.

**Befunde (Code gelesen, `app.py`)**
- [FAKT] Zeilen 17-19: `load_dotenv()`, dann `os.environ["GOOGLE_API_KEY"] = ""` und `os.environ["SERPAPI_API_KEY"] = ""` überschreiben die geladenen Schlüssel mit leeren Strings (die korrekten Zeilen sind auskommentiert) – App kann so nicht funktionieren.
- [FAKT] `FAISS.from_texts(response, …)` bekommt einen String statt einer Textliste (iteriert über Zeichen); Index wird bei **jeder** Anfrage neu gebaut und überschrieben (`faiss_index_store`), keine Deduplizierung, keine Quellenangabe, keine TTL.
- [FAKT] Modell `gemini-pro` (veraltet, [VERALTET-RISIKO]), kein Fehler-/Kostenlimit, kein Audit, Web-Suchergebnisse ungefiltert in den Agenten (Prompt-Injection-Fläche), `verbose=True`.
- [FAKT] Lizenz: README behauptet MIT mit Verweis auf `LICENSE`, aber die Datei fehlt im Klon und die API meldet keine Lizenz → die Vorab-Aussage "MIT" **ist nicht belegt**; ohne Lizenzdatei gilt rechtlich "alle Rechte vorbehalten" [ANNAHME: juristisch nicht geprüft]. 1 Stern, 4 Commits, Stand Februar 2025.

**Übernehmbare Muster:** keine. Allenfalls der didaktische Vier-Schritt-Aufbau (Ziel → Agent → Pipeline → UI) als Lehrbeispiel.

**Nicht übernehmen:** alles, insbesondere: Memory = Rohantworten in Vektor-DB ohne Quelle (Halluzinations-Propagation, Gegenteil der ADC-Memory-Hygiene), Secrets im Code-Pfad, unbegrenzte Tool-Nutzung, keine Tests.

**Daraus folgender ADR → ADR-R3** (kein Code übernehmen; als Negativ-Checkliste verwenden).

---

## 5. codecrafters-io/build-your-own-x

**Relevanz [FAKT/EMPFEHLUNG]:** Niedrig, nur Entscheidungshilfe. Repo enthält nur `README.md`, `ISSUE_TEMPLATE.md`, Banner (Inhaltsliste via `gh api .../contents`) – eine kuratierte Tutorial-Linksammlung ("Build your own Database / Docker / Interpreter …"), kein Code.

**Übernehmbare Muster**
- [EMPFEHLUNG] Nur als Nachschlagewerk bei Build-Entscheidungen im ADR (z. B. wenn "Eigenbau Scheduler/Queue" erwogen wird): erst prüfen, ob ein gewartetes Bauteil existiert (Einfachheits-Gate), Tutorial nur zum Verständnis.

**Lizenz/Wartung/Security**
- [FAKT] Keine Lizenz (`/license` → 404); Linksammlung, daher keine Code-Übernahme möglich/nötig. Aktiv gepflegt (Push 2026-11-19), 637 offene Issues/PRs. Verlinkte Fremdtutorials ungeprüft [OFFEN].

**Nicht übernehmen:** Tutorial-Code als Produktivbasis (Lernqualität, uneinheitliche Lizenzen/Qualität, keine Security-Reviews); "Neu bauen, weil lehrreich" als Argument.

**Daraus folgender ADR → ADR-R3.**

---

## 6. google-research/google-research (nur gezielte Unterordner)

**Relevanz [FAKT/EMPFEHLUNG]:** Sehr gering. Sammelrepo mit 767 Top-Level-Einträgen unabhängiger Forschungsprojekte, "not an officially supported Google product" (z. B. `table_rag/README.md`). Kein Agent-Framework. Lizenz: Quellcode Apache-2.0, Datensätze CC BY 4.0 (`README.md`). Kein Klon (Gesamtgröße ~1,2 GB laut API-`size` 1.210.792 KB); nur per `gh api` gezielt gelesen.

Gezielt geprüfte Unterordner:
| Ordner | Inhalt (gelesen) | Letzte Änderung (API) | Nutzen für ADC |
|---|---|---|---|
| `TimesX/dataset_agent` | "DatasetAgent": baut web-gestützten Textkontext für multimodale Zeitreihen-Prognose-Evaluation (ICML 2026), `orchestrator.py`, `event_pipeline.py`, `modules/`, `pyproject.toml`; Details nicht tief gelesen | 2026-06-23 | Muster Orchestrator/Event-Pipeline für Forecasting-/KPI-Agent (Finanzen), erst bei Bedarf [OFFEN] |
| `table_rag` | TableRAG (Millionen-Token-Tabellen), Python 3.10, faiss-cpu, langchain, `google-cloud-aiplatform`, openai | 2026-02-12 | Muster für RAG über große Tabellen (Controlling-Daten); Cloud-Abhängigkeiten ersetzen |
| `business_metric_aware_forecasting` | Forecasting-Evaluation, sktime-Baselines | 2026-02-12 | KPI-/Forecast-Evaluationsidee |
| `offline_online_bandits` | Bandit-Code (MAB) | 2024-08-05 | Idee für Modell-Routing als Bandit (Tier-Auswahl) – Forschungscode, nicht übernehmen |
| `llm4mobile` | nur `common.py`, `episode.proto` | 2026-02-12 | kein Nutzen |

Hinweis: Commit-Daten 2026-02-12 sind vermutlich Sammel-/Sync-Commits des Repos, kein Pflegesignal [ANNAHME].

**Nicht übernehmen:** Forschungscode als Abhängigkeit (keine Releases, keine Semver, kein Support, Abhängigkeiten ungepinnt/`requirements.txt`-grob); Daten-/Modell-Downloads ohne Lizenzprüfung je Projekt (CC BY 4.0 verlangt Attribution).

**Daraus folgender ADR → ADR-R4.**

---

## 7. NousResearch/hermes-agent (Orchestrator-/Memory-/Lernmuster)

**Relevanz [FAKT/EMPFEHLUNG]:** Hoch als **Muster** für Memory und kontrolliertes Lernen, niedrig als Plattform (Einzelnutzer-Agent). Python (3.589 `.py` außerhalb Tests), Gateway (Telegram/Discord/Slack/…), Cron, Delegation/Subagents, Skills-System, Curator, Session-Suche. Selbstbeschreibung "self-improving AI agent … closed learning loop" (README) [FAKT, Selbstangabe].

**Übernehmbare Muster**
- [FAKT] **Gedeckelte, kuratierte Memory-Dateien** `MEMORY.md`/`USER.md`; Inhalt geht als **eingefrorener Snapshot** zu Sitzungsbeginn ins System-Prompt, Zwischen-Schreibzugriffe landen auf Platte, ändern den Prompt aber nicht (`tools/memory_tool.py` Docstring); Tool-Beschreibung verlangt kompakte, hochsignifikante Einträge ("injected into every future turn"). [EMPFEHLUNG] Kontextfenster-Budgetierung für ADC-Second-Brain: kleine Kernmemory je Rolle + Snapshot-Prinzip (reproduzierbar, Cache-freundlich, auditierbar).
- [FAKT] Dateisperre (`fcntl`) und Batch-Operationen (`add/patch/remove`) im Memory-Store. [EMPFEHLUNG] In ADC statt Datei: PostgreSQL-Zeilen mit Versionierung, aber gleiche Operationen.
- [FAKT] **Skill-Lebenszyklus mit Curator** (`agent/curator.py`): inaktivitätsgetriggert, "never delete, only archive (recoverable)", gepinnte Skills ausgenommen, nur eigene/kuratierte Skills, Fork nutzt Hilfsmodell. [EMPFEHLUNG] Direkt passend zu ADC-Lernregel: Archivieren statt Löschen, Pin-Mechanismus, *aber* Änderungen mit Produktionswirkung nur als Vorschlag.
- [FAKT] **Skills Guard** (`tools/skills_guard.py`, 1.084 Zeilen): statischer Regex-Scan externer Skills, Vertrauensstufen builtin/trusted/community, Community-Funde blockieren; Datei benennt selbst eine bekannte Lücke (dynamische Schreibziele). Plus `skill_provenance.py`, `skill_lock.py`, `skills_ast_audit.py`. [EMPFEHLUNG] Provenienz + Lockfile + Scan als Pflicht für jeden Skill/Prompt-Baustein, als *Ergänzung*, nicht als Grenze.
- [FAKT] FTS5-Sitzungssuche mit LLM-Zusammenfassung (`session_search_tool.py`, README). [EMPFEHLUNG] Für ADC: Postgres-FTS + pgvector statt SQLite; Treffer mit Quellenpflicht (Sitzungs-ID/Zeitstempel).
- [FAKT] Approval-Subsystem mit vielen Prüfern (`tools/approval*.py`, u. a. Shell-Token-Parsing, "yolo"-Modus, Human-Wait, Gateway-Wait) und Delegations-Tool mit Resume (`delegate_tool_*`). [EMPFEHLUNG] Zustandsmodell "wartet auf Mensch" (Human-Wait, Lease, Resume) für die HITL-Inbox nachbauen.
- [FAKT] Cron mit Missed-Run-Behandlung, Incidents, Delivery-Queue (`cron/*`). [EMPFEHLUNG] Heartbeat-/Scheduler-Muster inkl. Missed-Run-Policy.
- [FAKT] **Supply-Chain-Härtung**: alle direkten Abhängigkeiten exakt gepinnt (`==`), keine Ranges, begründet mit einem Wurm-Vorfall auf PyPI am 2026-05-12 (Kommentar in `pyproject.toml`; Vorfall selbst nicht unabhängig geprüft [OFFEN]); schmale Kern-Abhängigkeiten, Provider-spezifisches in Extras. [EMPFEHLUNG] Übernehmen als ADC-Dependency-Policy (Pins + Lockfile + Extras).
- [FAKT] `SECURITY.md` §2.2: "The only security boundary against an adversarial LLM is the operating system … not the approval gate, not output redaction, not any pattern scanner." [EMPFEHLUNG] Als Leitsatz für ADC-Sicherheitsmatrix: Container/VM/Rootless ist die Grenze, Policy-Heuristiken sind Defense-in-Depth.

**Lizenz/Wartung/Security/Abhängigkeiten**
- [FAKT] MIT; v0.23.3 (2026-11-20); Push heute; ~75.000 Commits (!), 54.144 offene Issues+PRs → extrem hohe Änderungsrate, Pre-1.0-Version, nicht forkbar mit vertretbarem Aufwand.
- [FAKT] 1 veröffentlichtes Advisory, **high**, GHSA-p22p-9ph6-gmrh (2026-11-19): `env`-Datei aus Terminal-Backend (Docker/SSH) wird ungeprüft als Umgebungsvariablen in den Agenten-Prozess übernommen – Container-Escape-Klasse (Quelle: `gh api repos/NousResearch/hermes-agent/security-advisories`). Fix laut Beschreibung vorhanden ("before the fix"); ob in v0.23.3 enthalten [OFFEN]. Lehre: Rückkanäle Sandbox → Host sind die reale Angriffsfläche.
- [FAKT] Selbstbeschreibung "single-tenant personal agent" (`SECURITY.md` §2) → keine Mandantentrennung, keine Rollen/RBAC für Unternehmenskontext.
- [FAKT] Eigene Python-Anforderung `>=3.14` für gepinnte Kern-Abhängigkeiten (`pyproject.toml`, Marker `python_version >= '3.14'`) – Debian 13 liefert 3.13 [ANNAHME: Debian-13-Python-Version nicht erneut geprüft] → Installation bräuchte zusätzliche Python-Quelle.
- [FAKT] Superpowers listet Hermes als unterstützte Harness (README). Kein A2A-Beleg gefunden [OFFEN].

**Nicht übernehmen (Anti-Patterns)**
- Autonome Skill-Erzeugung/-Verbesserung mit sofortiger Wirkung ("nudges itself", "improves them during use", README) → verletzt ADC-Regel "keine selbstständige Änderung von Prompts/Policies mit Produktionswirkung". In ADC: Vorschlag → Sandbox-Test → Hakan-Freigabe.
- Agentenkuratierte Memory ohne Quellenpflicht/TTL (Halluzinations-Propagation, DSGVO-Löschung unklar).
- Dritt-Dienst Honcho-Nutzermodell/Cloud-Portale (Datenabfluss, Nutzerprofil bei externem Dienst) [FAKT, Selbstangabe README].
- Skill-Hubs/Marketplaces (`skills_hub_*`) als Bezugsquelle.
- "yolo"-Approval-Modus; Monolith mit >3.500 Python-Dateien; ein Prozess für Gateway + Ausführung.
- Approval-Heuristiken (Regex/Shell-Parsing) als Sicherheitsgrenze.

**Daraus folgender ADR → ADR-R5.**

---

## 8. Vergleichstabelle (Bewertung für ADC; [EMPFEHLUNG] basierend auf obigen [FAKT])

Skala: + günstig, o neutral, − ungünstig.

| Repo | Kosten | Sicherheit | DSGVO/Local-First | Wartung | Lock-in | Skalierbarkeit | Time-to-Value | Verwendung |
|---|---|---|---|---|---|---|---|---|
| deepseek-harness | + (MIT, kein Lizenzgeld) | − (unauditiert, Preview) | o (lokal 127.0.0.1, aber Node/Electron-Fläche) | − (Breaking Changes) | o (Cordis-Paradigma) | o | o | nur Muster |
| mattpocock/skills | + | o (Prompt-Text; Auto-Update −) | + (lokal, kein Dienst) | + (curated, klarer Scope) | + (agnostisch) | n/a | + | Vendoring (gepinnt), Muster |
| obra/superpowers | + | o (Telemetrie-Logo, Auto-Update) | o | + | + | n/a | + | Muster, Skills angepasst |
| gemini_agentic_ai | + | − | − (Cloud-Gemini+SerpAPI) | − (aufgegeben) | − | − | n/a | nicht verwenden |
| build-your-own-x | + | n/a | n/a | o | + | n/a | n/a | Nachschlagen |
| hermes-agent | + | − (high-Advisory, Einzelnutzer) | o (lokal möglich; Honcho/Portal extern) | − (Pre-1.0, 75k Commits) | o | − (Single-tenant) | o | Muster Memory/Lernen |
| google-research | + | o | o | − (Forschungscode) | + | o | − | nur Ideen, einzelne Ordner |

## 9. ADRs (alle Status `proposed`, Verantwortlicher: Hakan, Review-Datum: 2026-12-18)

### ADR-R1: DeepSeek Harness nur als Architekturmuster
- Kontext: [FAKT] MIT, aktiv, reiches Paketdesign (Sandbox-Stufen, Event-Log, Scheduler, otel, Subagent-Adapter), aber Developer Preview mit Breaking Changes und eigenem Sicherheitsvorbehalt (`SAFETY.md`).
- Optionen: A) als Orchestrator-Basis; B) als optionale, austauschbare Runtime hinter der ADC-Control-Plane; C) nur Muster.
- Entscheidung [EMPFEHLUNG]: **C**; B frühestens, wenn stabile Version ≥1.0 und Audit/Advisory-Historie vorliegen. Übernommen werden: Append-only Session-Event-Log, Tool-Pipeline-Reihenfolge, Sandbox-Stufen mit Default read-only, Postmortem-Format.
- Konsequenzen: Kein Node/Electron-Footprint auf dem Host; kein Lock-in; Muster müssen selbst (Rust/Python) umgesetzt werden. Eintrag in die Orchestrator-Matrix als "Option, nicht Fundament".
- Zurückgestellt: Adapter-Schnittstelle der Control Plane so definieren, dass dsh später als Runtime einsteckbar ist [ANNAHME].

### ADR-R2: Skill-/Methodik-Repos (skills, superpowers) als gepinntes Vendoring mit HITL-Anpassung
- Kontext: [FAKT] beide MIT, aktiv; Auto-Update-Installationspfade; superpowers weist Agenten ausdrücklich an, nicht beim Menschen nachzufragen; Telemetrie-Logo.
- Optionen: A) Plugin installieren (Auto-Update); B) Repos forken/vendoren (Commit-Pin), nur ausgewählte Skills übernehmen und ADC-spezifisch ändern; C) nichts übernehmen.
- Entscheidung [EMPFEHLUNG]: **B**. Übernahme-Kandidaten: Glossar-Konvention, Spec→Tickets→Triage, handoff (mit Redaktion), retro (nur Vorschläge), Fresh-Subagent + 2-Stufen-Review, verification-before-completion, Worktree-Isolation. Pflicht-Patch: "Rulings, not stalls" wird durch HITL-Entscheidungsklassen ersetzt; Telemetrie/Auto-Update aus.
- Konsequenzen: Pflegeaufwand für Fork-Delta (klein, Markdown); keine unbeaufsichtigten Prompt-Änderungen; Security-Review jeder Skill-Änderung (Provenienz, Hash) als Teil des Gates. Gilt für Entwicklungsagenten der Iterationen, nicht automatisch für Laufzeit-Agenten.

### ADR-R3: Keine Demo-/Lernrepos als Code-Quelle
- Kontext: [FAKT] gemini_agentic_ai defekt und ohne Lizenzdatei; build-your-own-x ohne Lizenz und nur Links.
- Optionen: A) Code übernehmen; B) nur als Negativ-Checkliste/Nachschlagewerk.
- Entscheidung [EMPFEHLUNG]: **B**. Negativ-Checkliste für Reviews: Secrets-Handling, Memory mit Quellenpflicht, Tool-/Kostenlimits, Injection-Filter, Tests. Einfachheits-Gate-Regel: vor "Eigenbau" prüfen, ob gewartete Komponente existiert; build-your-own-x nur zum Verständnis.
- Konsequenzen: Keine Lizenzrisiken; kein Code aus diesen Repos im ADC-Repo.

### ADR-R4: google-research nur selektiv, kein Abhängigkeitsbezug
- Kontext: [FAKT] Sammelrepo, Apache-2.0/CC BY 4.0, Forschungscode ohne Releases.
- Optionen: A) Unterordner einbinden; B) Ideen/Papers lesen, Implementierung neu mit gepflegten Bibliotheken; C) ignorieren.
- Entscheidung [EMPFEHLUNG]: **B**, Priorität niedrig; zurückgestellt bis Finanz-/Forecasting-Rolle (nach MVP). Kandidaten dann: `TimesX/dataset_agent`, `table_rag` (Detailanalyse [OFFEN]). Kein Gesamtklon (≈1,2 GB), nur Sparse/`gh api`.
- Konsequenzen: Kein Wartungsrisiko; Attribution (CC BY 4.0/Apache-NOTICE) bei jeder späteren Übernahme dokumentieren.

### ADR-R5: Lern- und Memory-Schleife nach Hermes-Mustern, aber freigabepflichtig und quellengebunden
- Kontext: [FAKT] Hermes bietet bewährte Muster (gedeckelte Memory, Snapshot, Curator "archivieren statt löschen", Skill-Scan/Provenienz, Session-Suche, gepinnte Abhängigkeiten); gleichzeitig high-Advisory, Single-Tenant, autonome Selbstverbesserung.
- Optionen: A) Hermes als Laufzeit-Agent einsetzen; B) Muster in ADC-Memory-/Lernschicht nachbauen (PostgreSQL+pgvector+FTS, Obsidian); C) kein Lernen im MVP.
- Entscheidung [EMPFEHLUNG]: **B**, MVP-Umfang klein: (1) Rollen-Kernmemory mit festem Token-Budget als Snapshot je Sitzung; (2) Einträge mit Pflichtfeldern `source`, `created_at`, `ttl`, `data_classification`, Dedup-Hash; (3) Lernvorschläge (Skill/Prompt/Memory-Änderung) landen als Pull-Request-artiger Vorschlag, Sandbox-Test, Freigabe durch Hakan; (4) Archivieren statt Löschen, Löschung nach DSGVO-Konzept separat; (5) Skill-/Prompt-Bausteine mit Provenienz-Hash + Lockfile + Scan, dazu OS-Isolation als eigentliche Grenze; (6) Dependency-Policy: exakte Pins + Lockfile. A) nur als isolierter Experimentier-Container ohne Zugriff auf Confidential+ Daten und frühestens nach Fix-Verifikation des Advisories [OFFEN].
- Konsequenzen: Kein neuer Dienst (nutzt vorhandene Postgres/Obsidian-Planung, Einfachheits-Gate eingehalten); Eigenaufwand für Memory-Schema; Lerngeschwindigkeit bewusst durch HITL gebremst.

## 10. Offene Punkte
- [OFFEN] Advisory-/Lizenz-Scan der Lockfiles (`pnpm-lock.yaml`, `uv.lock`) – nur in Sandbox-Stufe, nicht auf dem Host.
- [OFFEN] Ob GHSA-p22p-9ph6-gmrh in hermes v0.23.3 behoben ist.
- [OFFEN] deepseek-harness: A2A-Unterstützung, Ergebnis eines unabhängigen Audits.
- [OFFEN] Juristische Bewertung des fehlenden `LICENSE` bei gemini_agentic_ai (irrelevant bei Nichtnutzung).
- [OFFEN] Detailanalyse google-research-Unterordner (erst nach MVP).
- [OFFEN] Debian-13-Python-Version vs. hermes `>=3.14`-Pins.

## 11. Quellen (alle abgerufen 2026-11-20)
- GitHub REST API via `gh api`: `repos/deepseek-ai/deepseek-harness`, `repos/mattpocock/skills`, `repos/obra/superpowers`, `repos/ardyadipta/gemini_agentic_ai`, `repos/codecrafters-io/build-your-own-x`, `repos/NousResearch/hermes-agent`, `repos/google-research/google-research` (je `/`, `/security-advisories`, `/releases/latest`, `/commits?per_page=1`, `/contents`), zusätzlich `repos/google-research/google-research/contents/{TimesX/dataset_agent,table_rag,llm4mobile,business_metric_aware_forecasting,offline_online_bandits}`.
- Lokale Klone (flach, Stand 2026-11-20): `/home/hb/Dokumente/ADC_refs/{deepseek-harness,skills,superpowers,gemini_agentic_ai,hermes-agent}`; gelesene Dateien: deepseek `README.md`, `SAFETY.md`, `package.json`, `docs/architecture.md`, `docs/tool-execution-pipeline.md`, `packages/{sandbox,team,schedule}/README.md`; skills `README.md`, `SCOPE.md`, `GLOSSARY.md`, `skills/productivity/handoff/SKILL.md`, `skills/engineering/retro/SKILL.md`; superpowers `README.md`, `hooks/session-start`, `skills/subagent-driven-development/SKILL.md`, `package.json`; gemini `app.py`, `requirements.txt`, `README.md`; hermes `README.md`, `SECURITY.md`, `pyproject.toml`, `tools/memory_tool.py`, `tools/skills_guard.py`, `agent/curator.py`, Dateiverzeichnisse `tools/`, `agent/`, `cron/`.
- Repo-URLs: https://github.com/deepseek-ai/deepseek-harness · https://github.com/mattpocock/skills · https://github.com/obra/superpowers · https://github.com/ardyadipta/gemini_agentic_ai · https://github.com/codecrafters-io/build-your-own-x · https://github.com/NousResearch/hermes-agent · https://github.com/google-research/google-research
- Advisory: https://github.com/NousResearch/hermes-agent/security/advisories (GHSA-p22p-9ph6-gmrh).
