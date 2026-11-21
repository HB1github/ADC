# 05 – Prozess-Engine-ADR und Second-Brain-Stack

Stand: 2026-11-20 (alle Abrufdaten 2026-11-20). Stufe 0b, Punkt 5. Kein Install, keine Dienste gestartet; nur Lesen (`gh api`, WebFetch, WebSearch).
Markierung: [FAKT] (+Quelle), [ANNAHME], [EMPFEHLUNG], [OFFEN]. Versionen/Sterne/Termine = [VERALTET-RISIKO].

---

## 1. ADR-005: Prozess-Engine im MVP

- **Status:** `proposed`
- **Verantwortlicher:** Hakan
- **Review-Datum:** 2027-02-20 (oder früher, sobald der erste Prozess auftaucht, den Trinity/Paperclip nicht abbilden kann)

### 1.1 Kontext

- [FAKT] Master-Prompt 0b/5 verlangt: n8n vs. Camunda/BPMN vs. beides, nicht beides im MVP ohne Begründung; Einfachheits-Gate max. 3 neue Dienste im MVP (`/tmp/.../PREAMBLE.md`, `ADC_Master_Prompt.md` Z. 96).
- [FAKT] Master-Prompt 0b/10: BPMN-2.0-XML unter `PROCESSES/*.bpmn` ist die **Quelle der Wahrheit** für die Prozesslandkarte, öffnbar im Camunda Modeler; n8n-Workflows (falls im Scope) als JSON-Export.
- [FAKT] Trinity und Paperclip haben laut eigener Erstanalyse **keine** BPMN-/n8n-Engine (`references/TRINITY_FIRST_LOOK.md` Z. 82, `references/PAPERCLIP_FIRST_LOOK.md` Z. 80), aber Scheduler, Gates, Audit (siehe 1.4).
- [FAKT] Plattform läuft in QEMU-VM; Trinity empfiehlt dort 16 GB RAM (`TRINITY_FIRST_LOOK.md` Z. 38, `docs/DEPLOYMENT.md`). Hostseitig 31 GiB RAM, 27 GiB verfügbar (`hardware_inventory.md` Z. 4). [ANNAHME] VM-Budget ca. 15 GB laut Auftrag; die Control Plane (Trinity/Paperclip + Postgres + Redis + Agent-Container) verbraucht davon bereits den Großteil.

### 1.2 Lizenzprüfung (Pflicht)

| Komponente | Lizenz | Lizenztext-Link | Befund |
|---|---|---|---|
| **Camunda Modeler (Desktop)** | MIT | https://github.com/camunda/camunda-modeler/blob/develop/LICENSE (Abruf 2026-11-20; `gh api repos/camunda/camunda-modeler` → `MIT`) | [FAKT] "The MIT License (MIT), Copyright (c) 2015-present Camunda Services GmbH". Eingebettetes bpmn-js/dmn-js/form-js steht unter der **bpmn.io-Lizenz** (https://bpmn.io/license, im README verlinkt, Text selbst nicht gelesen → [OFFEN]: Wortlaut prüfen, ob Wasserzeichen-Pflicht nur beim *Einbetten* der Bibliothek in eigene Web-UIs greift; für reine Desktop-Nutzung irrelevant [ANNAHME]). Letzter Release v5.53.0 (2026-11-04) [VERALTET-RISIKO]. **Unabhängig von der Engine nutzbar.** |
| **Camunda 8 Self-Managed** | **Camunda License 1.0** (proprietär) für den Hauptteil, nur einzelne Teile Apache-2.0 | https://github.com/camunda/camunda/blob/main/licenses/CAMUNDA-LICENSE-1.0.txt ; Einordnung README: https://github.com/camunda/camunda#license | [FAKT] Lizenzgewährung gilt nur "to Use in or for the purpose of Using the Software in Non-Production Environment"; "Non-Production Environment" = Entwicklung, Staging, Test, QA, Demo, Evaluation, "not for any live or production systems"; für anderes Kauf einer kommerziellen Lizenz nötig (`CAMUNDA-LICENSE-1.0.txt`). [FAKT] Seit 8.6 (8. Okt 2024) Produktionslizenz für alle Self-Managed-Komponenten: https://camunda.com/blog/2024/10/camunda-licensing-what-you-need-to-know/ ("Free for development only"; Web Modeler free für bis zu 5 Nutzer, nicht-produktiv). [FAKT] Es existiert laut Websuche eine kostenlose Produktionslizenz nur für gemeinnützig/akademisch/rein privat-nichtkommerziell (https://forum.camunda.io/t/camunda-8-self-managed-free-edition-in-production-and-enterprise-feature-differences/68245, nur Suchsnippet, nicht vollständig gelesen → [OFFEN]). **ADC als Unternehmensplattform = kommerziell → Produktivlizenz (kostenpflichtig, Preis [OFFEN]).** Kein Free-in-Production. |
| **Camunda 7 Community (CE)** | Apache-2.0 | https://github.com/camunda/camunda-bpm-platform | [FAKT] **EOL.** Repo archiviert (`archived: true`), letzter Push 2025-11-04; Beschreibung: "Camunda 7 CE is End of Life (EoL)". Letzter Feature-Release 7.24 am 14.10.2025, "no more Camunda 7 Community Edition releases after that date" (https://forum.camunda.io/t/camunda-7-community-end-of-life-eol-clarification/60208). Enterprise-Support läuft separat weiter (kommerziell; Termine laut Websuche bis 2030/2032, nicht primär verifiziert → [OFFEN]). **Keine Security-Patches mehr → für Neuprojekt ausgeschlossen.** |
| **Operaton** (Fork von Camunda 7 CE) | Apache-2.0 | https://github.com/operaton/operaton/blob/main/LICENSE | [FAKT] **Existiert und aktiv**: Repo angelegt 2024-10-15, `pushed_at` 2026-11-20, nicht archiviert; Release v2.2.2 (2026-11-20), v2.2.1 (2026-11-07); mind. 100 Commits in den letzten 30 Tagen (API-Cap 100), ≥100 Contributors (`gh api`, Abruf 2026-11-20). Roadmap öffentlich: 2.3 im April 2027, 2.4/3.0 Oktober 2027 (https://operaton.org/, Abruf 2026-11-20). README: Apache-2.0, "no open-core model, no commercial editions", Community-Projekt ohne Einzelfirma, JVM 17–25, Postgres unterstützt, MCP-Server erwähnt (https://github.com/operaton/operaton). Adopter laut Website u. a. Den Haag, Rotterdam, Utrecht, d.velop, Swisscom (Eigenangabe). [OFFEN] kein formaler Support/SLA außer Dienstleistern; Bus-Faktor, Security-Advisory-Prozess (API lieferte 4 Einträge, nicht ausgewertet), Reife der „web apps preview“ in 2.2. [VERALTET-RISIKO] |
| **n8n** | Sustainable Use License 1.0 (fair-code, **nicht OSI-Open-Source**); `.ee.`-Dateien unter n8n Enterprise License | https://github.com/n8n-io/n8n/blob/master/LICENSE.md ; Enterprise: https://github.com/n8n-io/n8n/blob/master/LICENSE_EE.md ; FAQ: https://docs.n8n.io/sustainable-use-license/ → leitet auf `n8n-community-license` (Quelle gelesen via https://github.com/n8n-io/n8n-docs/blob/main/docs/n8n-community-license/license-faq.md) | [FAKT] "You may use or modify the software only for your own internal business purposes or for non-commercial or personal use. You may distribute the software or provide it to others only if you do so free of charge for non-commercial purposes." [FAKT] Erlaubt laut FAQ: eigenes Geschäft betreiben, mehrere Instanzen, n8n hinter dem eigenen Produkt, Kunden-Automationen, solange Kunden nicht bauen/ändern können. **Verboten:** n8n als Dienst hosten, wo Kunden Workflows bauen; externen Endnutzern Workflow-Bau (UI/API/MCP/AI-Agent) erlauben; Fork als eigenes Automationsprodukt; White-Label; Enterprise-Features ohne Lizenz. [FAKT] Community-Edition ohne u. a. SSO (SAML/LDAP), Projects, Git-Versionskontrolle, External Secrets, Log-Streaming, Multi-Main (https://docs.n8n.io/hosting/community-edition-features/). Version n8n@2.48.7 (2026-11-20) [VERALTET-RISIKO]. |

[FAKT] Quelle für alle `gh api`-Werte: GitHub REST API, Abruf 2026-11-20.

### 1.3 Optionen

| Kriterium | **A: Keine Engine; BPMN-XML als Doku/SoT + Modeler** | B: n8n | C: Camunda 8 SM | D: Operaton (C7-Fork) | E: beides (n8n + BPMN-Engine) |
|---|---|---|---|---|---|
| Neue Dienste im MVP | 0 | +1 (+ ggf. eigene Postgres-DB, kann vorhandene Instanz mit eigenem Schema/DB nutzen) | +1…n (Orchestration Cluster, Connectors; Optimize/Elasticsearch optional) | +1 (JVM) | +2 |
| Kosten | 0 € | 0 € (intern); Enterprise-Features kostenpflichtig | **Produktionslizenz kostenpflichtig** [OFFEN: Preis] | 0 € | wie B + D |
| Lizenz für ADC (kommerziell, intern) | MIT (Modeler) | erlaubt, solange nur ADC-Team Workflows erstellt; Grenze bei späterer Kunden-Selbstbedienung | Produktion nur mit Kauf | Apache-2.0, unbeschränkt | gemischt |
| Lock-in | gering (BPMN 2.0 ISO-Standard, Camunda-Extensions `camunda:`/`zeebe:` vermeiden [EMPFEHLUNG]) | mittel-hoch (proprietäres JSON-Workflowformat, Lizenzbindung) | hoch (Zeebe-Extensions, Lizenz) | mittel (Camunda-7-Dialekt, aber Standard-BPMN) | hoch |
| Sicherheit | keine Laufzeitfläche | Credentials-Store, Webhooks, große Angriffsfläche (Community-Plugins, Code-Nodes) [ANNAHME] | gut dokumentiert, aber Lizenz | JVM/Spring, Advisories prüfen [OFFEN] | größte Fläche |
| DSGVO | trivial (Dateien in Git) | selbstgehostet OK; Telemetrie/Version-Notifications abschaltbar prüfen [OFFEN] | selbstgehostet OK | selbstgehostet OK | wie B+D |
| Wartung | n/a (Modeler aktiv, v5.53.0) | sehr aktiv, Firma | aktiv, Firma | aktiv, Community, ohne SLA | – |
| RAM (grob) | 0 (Modeler läuft auf dem Host, nicht in der VM) | [ANNAHME] ~0,5–1 GB (Node-Prozess, Postgres extern); keine offizielle Mindestzahl gefunden → [OFFEN] | [ANNAHME] ≥ 2–4 GB schon im Lightweight-Modus (JVM + H2/Secondary Storage), mit Elasticsearch deutlich mehr; offizielle Zahlen nicht gefunden → [OFFEN] | [ANNAHME] ~0,5–1 GB JVM (Engine + Webapps); nicht gemessen | Summe |
| Time-to-Value | sofort | Tage (Integrationen vorhanden), aber doppelt zur Trinity/Paperclip-Scheduler | Wochen | Wochen (Java-Know-how, BPMN-Service-Tasks/Worker nötig) | am langsamsten |
| Auswirkung auf ADC-Plattformidentität | passt zu "Prozesse als Dokument, Agenten führen aus" | verschiebt Ausführungslogik in ein Low-Code-Tool neben der Control Plane (zweite Wahrheit für Ablauf/Audit) | wie B, dazu Lizenzabhängigkeit eines Anbieters | Standard-BPMN-Ausführung, ADC-kompatibel, aber Java-Stack neben Python/Node | Doppelstruktur |

[ANNAHME] RAM-Werte sind Größenordnungen aus Architekturwissen, nicht aus Doku zitiert; vor Entscheidung in der VM messen. Camunda-Docs nennen für Compose "Lightweight" (Orchestration Cluster + Connectors, H2) vs. "Full" (zusätzlich Optimize, Hub, Identity, Keycloak, Postgres, Elasticsearch) und raten von Compose in Produktion ab (https://docs.camunda.io/docs/self-managed/quickstart/developer-quickstart/docker-compose/, Abruf 2026-11-20).

### 1.4 Was Trinity/Paperclip bereits mitbringen

- [FAKT] Trinity: Scheduler als eigener Dienst, `agent_schedules`, `schedule_executions` (Ledger), Idempotency-Keys, Crash-Recovery; Gates `agent_skill_gates`/`skill_gate_requests`/`operator_queue` (Skill-Ebene, Approver Person oder `role:*`, Deadline); Audit append-only. Es fehlt: BPMN/n8n (`TRINITY_FIRST_LOOK.md` Z. 31, 71, 74, 82).
- [FAKT] Paperclip: `routines`, `heartbeat_runs`, `agent_wakeup_requests`; `approvals`, Execution-Policy je Issue (Stufen review/approval, runtime-erzwungen); Tickets/Goals/Projects. Es fehlt: BPMN/n8n (`PAPERCLIP_FIRST_LOOK.md` Z. 26, 29, 63, 65, 80).
- [EMPFEHLUNG] Die Plattform-Primitive (Zeitsteuerung, Human Approval, Wiederaufnahme nach Crash, Audit) decken die MVP-Prozesse (lineare Kette mit HITL-Gates) bereits ab. Fehlend: Timer-Eskalation über mehrere Rollen, parallele Gateways, Kompensation – **nicht MVP-kritisch** [ANNAHME].

### 1.5 Reicht BPMN-XML ohne Engine?

- [FAKT] BPMN 2.0 ist ein standardisiertes Austauschformat; Camunda Modeler editiert es lokal unter MIT. Master-Prompt 0b/10 verlangt genau das: `PROCESSES/*.bpmn` mit Diagramminformationen als Quelle der Wahrheit.
- [EMPFEHLUNG] **Ja, im MVP.** BPMN dient als versionierte, reviewbare Spezifikation (Git-Diff, ADR-Verweise). Ausführung erfolgt durch Trinity/Paperclip-Mechanismen (Schedule, Gate, Ticket). Risiko "Doku driftet von Realität": Gegenmaßnahme: je BPMN-Task ein Verweis (`documentation`/ID) auf Linear-Issue-Template bzw. Trinity-Skill/Gate; QM-Agent prüft Drift quartalsweise. [ANNAHME]
- [EMPFEHLUNG] Camunda-/Zeebe-spezifische Erweiterungen (`camunda:*`, `zeebe:*`) im XML vermeiden, damit ein späterer Wechsel zu Operaton/Camunda frei bleibt (Lock-in-Minimierung).
- [OFFEN] Modeler-Kompatibilität der erzeugten XML ohne Test nicht bestätigt (kein Install erlaubt); `xmllint` nur Wohlgeformtheit.

### 1.6 Entscheidung

- [EMPFEHLUNG] **MVP: Option A.** Keine Prozess-Engine. BPMN-2.0-XML in Git (`PROCESSES/*.bpmn`) + Camunda Modeler (MIT, Desktop, Host) als Editor. Ausführung über Trinity-Scheduler/Gates bzw. Paperclip-Routines/Approvals plus Linear-HITL.
- [EMPFEHLUNG] **Nicht** Camunda 8 (Produktionslizenz kostenpflichtig, Lock-in) und **nicht** Camunda 7 CE (EOL, keine Patches).
- [EMPFEHLUNG] **Nicht beides.** Wenn nach dem MVP eine Engine nötig wird, Entscheidungsregel:
  - Externe API-/SaaS-Integrationen ohne Langläufer (Webhooks, Mail, Social-Posting-Vorbereitung): n8n (nur internes ADC-Team baut Workflows; JSON-Export ohne Credentials nach `PROCESSES/n8n/`; Grenze: sobald externe Nutzer/Kunden Workflows erstellen sollen, Enterprise-Lizenz nötig).
  - Langlaufende, gateway-reiche Human-Task-Prozesse mit Timern/Eskalation: Operaton (Apache-2.0) statt Camunda 8, zuvor Spike (RAM, Advisories, Support).
  - Nie beide gleichzeitig produktiv, solange nicht ein konkreter Prozess begründet beide braucht.
- [EMPFEHLUNG] Trigger für Neubewertung (Review): (1) Prozess mit parallelen Pfaden/Kompensation, den Gates nicht abbilden; (2) > ~5 manuelle Integrationsskripte, die n8n-Nodes ersetzen würden; (3) Auditoren verlangen ausführbare, verifizierte Prozessmodelle.

### 1.7 Konsequenzen

- Positiv: 0 neue Dienste, 0 € Lizenz, 0 RAM in der VM, reversibel, Standardformat.
- Negativ: keine automatische Durchsetzung des BPMN-Ablaufs; Disziplin/Drift-Check nötig; ggf. Mehraufwand beim späteren Engine-Einsatz (Service-Task-Mapping).
- Lizenzpflege: ADR-Review muss n8n-SUL-Grenze (Kunden-Selbstbedienung) und Camunda-8-Produktionsklausel erneut prüfen.

---

## 2. Second-Brain-Stack (Kurzbewertung)

| Baustein | Lizenz (Quelle, Abruf 2026-11-20) | DSGVO | MVP-Eignung | Empfehlung |
|---|---|---|---|---|
| **Obsidian** | [FAKT] proprietär, "free for all purposes, including personal, commercial, and non-profit use"; bezahlte Commercial-Lizenz optional (https://obsidian.md/license). Offenheit des Quellcodes nicht gesagt; [ANNAHME] closed source, nur Plugins/Releases-Repo öffentlich (`obsidianmd/obsidian-releases`, v1.15.1 vom 2026-11-12 [VERALTET-RISIKO]) | Vault = lokale Markdown-Dateien in Git, kein Account nötig; Daten verlassen Host nur über optionale Sync/Publish/Community-Plugins [ANNAHME] | **Hoch.** Kein Dienst im Sinne des 3er-Gates (Desktop-App auf Host); Agenten schreiben direkt Markdown in Git | Adopt. Community-Plugins nur mit Review (Supply-Chain), Vault-Struktur laut Master-Prompt. Lock-in gering (Markdown). |
| **Nextcloud** | [FAKT] AGPL-3.0 (`gh api repos/nextcloud/server`; https://github.com/nextcloud/server) | Selbstgehostet, EU-Residenz kontrollierbar; Verzeichnis-/Rechtekonzept und Löschfristen selbst umzusetzen [ANNAHME] | **Niedrig-mittel im MVP.** [FAKT] ≥128 MB RAM/Prozess, empfohlen 512 MB (https://docs.nextcloud.com/server/latest/admin_manual/installation/system_requirements.html); braucht Webserver + DB (Postgres 14–18 unterstützt) → ein weiterer Dienst plus Angriffsfläche. AGPL: nur relevant bei Änderung + Netzzugriff Dritter | **Defer.** MVP: Git + Obsidian + Dateiablage reichen. Nextcloud erst, wenn Kalender-/Datei-Sync mit Menschen/Mobile nötig (Dashboard-Modul 3). |
| **pgvector** | [FAKT] PostgreSQL-ähnliche Lizenz (LICENSE: "Portions Copyright (c) 1996-2026, PostgreSQL Global Development Group", GitHub zeigt NOASSERTION; https://github.com/pgvector/pgvector/blob/master/LICENSE); aktuelle Tags v0.8.7/v0.8.6; unterstützt Postgres 13+; HNSW-Index (README) [VERALTET-RISIKO] | Reine Extension in eigener Postgres; Embeddings können personenbezogene Daten enthalten → Löschkonzept (TTL, Löschung per Quell-ID) nötig [EMPFEHLUNG]; Embeddings lokal erzeugen (Ollama), nicht per Cloud-API für klassifizierte Daten | **Hoch.** Kein zusätzlicher Dienst, wenn Trinity/Paperclip ohnehin Postgres nutzen (beide: ja, `TRINITY_FIRST_LOOK.md` Z. 17; Paperclip PostgreSQL) | Adopt, in bestehender Postgres als zusätzliche Extension/Tabelle. [OFFEN] Extension-Verfügbarkeit im von Trinity/Paperclip genutzten Postgres-Image (ggf. `pgvector/pgvector`-Image) prüfen. |

[EMPFEHLUNG] MVP-Second-Brain = Obsidian-Vault (Markdown in Git) + pgvector in vorhandener Postgres; Nextcloud verschieben. Das hält die Zahl neuer Dienste bei 0–1 und erfüllt das 3-Dienste-Gate.

---

## 3. Vergleich gesamt (Kosten, Sicherheit, DSGVO, Wartung, Lock-in, Skalierbarkeit, Time-to-Value)

| Option | Kosten | Sicherheit | DSGVO | Wartung | Lock-in | Skalierbarkeit | Time-to-Value |
|---|---|---|---|---|---|---|---|
| A BPMN-Doku + Modeler | 0 | keine Laufzeit-Fläche | trivial | Modeler aktiv | gering | manuelle Disziplin | sofort |
| B n8n | 0 (intern) | mittel (Creds/Webhooks) | ok, Telemetrie prüfen | sehr aktiv | mittel-hoch | gut (Queue-Mode; Multi-Main ist EE) | Tage |
| C Camunda 8 SM | Lizenz [OFFEN] | gut | ok | aktiv | hoch | sehr gut | Wochen |
| D Operaton | 0 | Advisories prüfen [OFFEN] | ok | aktiv, ohne SLA | mittel | gut | Wochen |
| E beides | 0–Lizenz | schlechteste | ok | doppelt | hoch | – | langsam |
| Camunda 7 CE | – | **EOL, keine Patches** | – | **keine** | – | – | ausgeschlossen |

---

## 4. Offene Punkte

- [OFFEN] Camunda-8-Produktivlizenz: Preis/Konditionen (Vertrieb), Zugangskriterien der kostenlosen Non-Commercial-Produktionslizenz (Primärquelle nicht gelesen).
- [OFFEN] bpmn.io-Lizenz-Wortlaut (https://bpmn.io/license) nicht gelesen.
- [OFFEN] RAM-Realwerte von n8n, Operaton, Camunda 8 Lightweight: in der VM messen (nur falls Option wechselt).
- [OFFEN] Operaton: Security-Advisories, SLA/Support, Stabilität der 2.2-Web-Apps.
- [OFFEN] n8n: Telemetrie/Diagnostics-Abschaltung für DSGVO; Verifikation, dass keine `.ee.`-Features genutzt werden.
- [OFFEN] Camunda-7-EE-Supportdaten (2030/2032) nur aus Suchsnippets.
- [OFFEN] pgvector im Postgres-Image von Trinity/Paperclip.
- [OFFEN] Obsidian-Quellcode-/Telemetrie-Status; Nextcloud-Sicherheitsbewertung nicht vertieft.

## 5. Quellenliste (alle Abruf 2026-11-20)

- https://github.com/camunda/camunda-modeler (+ `/blob/develop/LICENSE`, `gh api` Release v5.53.0)
- https://github.com/camunda/camunda (README Abschnitt License; `/blob/main/licenses/CAMUNDA-LICENSE-1.0.txt`)
- https://camunda.com/blog/2024/10/camunda-licensing-what-you-need-to-know/
- https://docs.camunda.io/docs/self-managed/quickstart/developer-quickstart/docker-compose/
- https://docs.camunda.io/docs/self-managed/reference-architecture/
- https://forum.camunda.io/t/camunda-7-community-end-of-life-eol-clarification/60208
- https://github.com/camunda/camunda-bpm-platform (archiviert)
- https://forum.camunda.io/t/camunda-8-self-managed-free-edition-in-production-and-enterprise-feature-differences/68245 (nur Suchtreffer)
- https://github.com/operaton/operaton ; https://operaton.org/
- https://github.com/n8n-io/n8n/blob/master/LICENSE.md ; https://github.com/n8n-io/n8n-docs/blob/main/docs/n8n-community-license/license-faq.md ; https://github.com/n8n-io/n8n-docs/blob/main/docs/n8n-community-license/README.md ; https://docs.n8n.io/hosting/community-edition-features/
- https://obsidian.md/license ; https://github.com/obsidianmd/obsidian-releases
- https://github.com/nextcloud/server ; https://docs.nextcloud.com/server/latest/admin_manual/installation/system_requirements.html
- https://github.com/pgvector/pgvector
- Intern: `docs/iteration-0/references/TRINITY_FIRST_LOOK.md`, `PAPERCLIP_FIRST_LOOK.md`, `hardware_inventory.md`, `ADC_Master_Prompt.md`
- Nicht aufgelöst: https://docs.n8n.io/sustainable-use-license/ als eigene Seite (404-ähnlich, Inhalt stattdessen aus n8n-docs-Repo), https://camunda.com/blog/2025/02/camunda-7-community-edition-end-of-life/ (404).
