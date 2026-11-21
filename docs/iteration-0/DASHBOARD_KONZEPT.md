# Dashboard-Konzept (Wireframes, kein Code)

Stand 2026-11-20 · Status: `proposed` · Verantwortlicher: Hakan · Review: 2026-12-18 (mit ADR-0001)
Quellen (lokal): `DECISIONS/ADR-0001-adopt-fork-build.md` (§3.1 Dashboard = Adopt + Extend), `docs/iteration-0/references/PAPERCLIP_FIRST_LOOK.md`, `PAPERCLIP_TEST.md`, `research/00_ADOPT_FORK_BUILD_ANALYSE.md`, `research/04_LINEAR_EVALUIERUNG.md`, `research/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md`, `ADC_Master_Prompt.md` Stufe 0c Punkt 11.

## 0. Grundsätze

- [ANNAHME] Arbeitsgrundlage ADR-0001 Option D2: Paperclip-UI (React/Vite, TypeScript) wird übernommen; ADC-Module kommen als Plugin-UI/eigene Seiten, die nur über die `adc-core`-API lesen und schreiben. TypeScript ist ausschließlich Zielsprache, hier kein Code.
- [EMPFEHLUNG] Das Dashboard trifft keine Sicherheitsentscheidung. Jede Aktion läuft über `adc-core` (Policy, Audit, signiertes Token). Die UI zeigt an und sammelt Eingaben.
- [EMPFEHLUNG] Alle Module zeigen eine Datenklasse (`Public/Internal/Confidential/Restricted`) und ein Audit-Verweis-Icon je Eintrag.
- [FAKT] Paperclip-Hire-Gate, Budgets/Pause, `activity_log`, Agent-/Run-Verwaltung sind vorhanden und praktisch getestet (PAPERCLIP_TEST.md §§5-6). Hash-Kette, Signatur, Risiko-Score, Rollback-Plan fehlen (FIRST_LOOK Tabelle). Eine Aussage zur konkreten UI-Ausprägung einzelner Paperclip-Seiten ist [OFFEN] (UI nur per HTTP geprüft, nicht Seite für Seite).

## 1. Übersicht: Abdeckung durch Paperclip vs. ADC

| # | Modul | Paperclip liefert | ADC ergänzt | MVP (2 Wochen) | Priorität |
|---|---|---|---|---|---|
| 1 | Agenten- & Rollenmatrix | Agenten, `reportsTo`-Org, Status, Pause, Heartbeat-Runs [FAKT] | Rolle aus YAML, Datenklasse, Tool-Rechte, Abhängigkeiten, Policy-Abweichung | nein (Paperclip-UI nutzen) | P1 |
| 2 | Kanban via Linear MCP | eigene `issues`/Board (Doppelung zu Linear) [FAKT] | Linear-Spiegel-Ansicht, Sync-Status | nein (Linear-Views direkt) | P2 |
| 3 | Kalender & Meilensteine | nichts Belegtes (nur `routines`) [OFFEN] | Linear-Milestones/Cycles, Nextcloud-CalDAV | nein | P3 |
| 4 | Prozess-/Workflow-Monitor | `heartbeat_runs`, `routines`, Fehlerstatus [FAKT] | BPMN-Zuordnung (Engine nicht im MVP), n8n nur falls später | nein | P3 |
| 5 | Finanzen & Token/Compute | `budget_policies`, `cost_events`, Pause bei Limit [FAKT] | Modell/Tier/Datenklasse, lokale GPU-Kosten, Router-Ersparnis | nein (Paperclip-Budgets) | P2 |
| 6 | Security & Compliance | `activity_log` ohne Schutz [FAKT] | Klassifizierungsverstöße, Audit-Verify, PQC-Status, Secret-Rotation, Scans | minimal: Audit-Verify-Seite | P1 |
| 7 | Second-Brain-Suche | Plugin `plugin-llm-wiki`, Dokumente [FAKT]; kein Obsidian/pgvector | Hybridsuche Obsidian/Nextcloud/ADRs mit Quellenpflicht | nein | P3 |
| 8 | HITL-Inbox | `approvals` (Hire-Gate, Execution-Policy) [FAKT] | Risiko-/Kostenscore, Diff, Rollback-Plan, Signatur-Freigabe | ja, als Linear-Workflow (Web-UI später) | P1 |
| 9 | Multimodal | nichts Belegtes [OFFEN] | Chat, lokale STT/TTS (Modelle: `research/03`) | nein | P4 |

Kernaussage [EMPFEHLUNG]: Adopt = 1 (Basis), 5 (Basis); Extend = 1, 4, 5, 8; Build = 3, 6, 7, 9. Kein Voll-Eigenbau in Iteration 1 (ADR-0001 §3.1).

## 2. Layout-Rahmen

```
+--------------------------------------------------------------------------+
| ADC  [Company v]  Suche (Strg+K)      Budget Monat 42%  Audit OK  [Hakan]|
+----------+---------------------------------------------------------------+
| Agenten  |  <Modul-Inhalt>                                               |
| Kanban   |                                                               |
| Kalender |                                                               |
| Prozesse |                                                               |
| Finanzen |                                                               |
| Security |                                                               |
| Wissen   |                                                               |
| HITL (3) |   (Badge = offene Freigaben)                                  |
| Chat     |                                                               |
+----------+---------------------------------------------------------------+
| Kill-Switch [Alle Agenten pausieren]   Core: verbunden  Ollama: bereit   |
+--------------------------------------------------------------------------+
```

- Kopfzeile: Audit-Kette grün/rot (Ergebnis von `adc-core verify`), Monatsbudget, Core-/Ollama-Health.
- Kill-Switch pausiert Agenten über Paperclip-Pause und sperrt im Broker neue Tokens. [ANNAHME]

## 3. Module

### 3.1 Agenten- & Rollenmatrix [Adopt + Extend]

```
Agent        Rolle(YAML)  Status     Last  Daten  Modell-Tier  Hängt ab von
ceo          ceo          idle        3%   Conf.  T2           -
dev-1        dev          running    71%   Int.   T0 qwen3.5   pm-1
qm-1         qm           blocked     0%   Int.   T0           dev-1 (Review)
[!] security-1: Policy-YAML weicht von Paperclip-Rolle ab  -> [Details]
Abhängigkeitsgraph: ceo -> pm-1 -> dev-1 -> qm-1 -> security-1
```
- Daten: Paperclip `agents`/`heartbeat_runs` (Status, Auslastung), ADC-YAML (Rolle, Datenklasse, Tier). Abweichung = Audit-Ereignis (ADR-0001 §4).
- Aktionen: Pause/Resume (Paperclip), Rollenänderung nur über YAML-PR plus HITL.

### 3.2 Projekt-/Kanban-Steuerung via Linear [Extend/Build]

```
Backlog | Ready | In Progress(Agent) | In Review | Awaiting HITL | Approved | Done
 [ADC-12 role:dev risk:low] ...     (Filter: role: [dev v] hitl: [alle v])
Sync: Polling 60 s, letzter Lauf 12:01:04, Abweichungen 0
```
- [EMPFEHLUNG] Statusmodell und Labels exakt nach `research/04` §4.2/4.4. Nur Gateway setzt `Approved`/`Done`.
- [EMPFEHLUNG] MVP: Linear-UI mit gespeicherten Views je Rolle; Dashboard-Modul erst, wenn Sync stabil. Paperclip-eigenes Board nur lesend, um Doppelung zu vermeiden. [ANNAHME]

### 3.3 Kalender & Meilensteine [Build, spät]

```
KW 48    Mo        Di        Mi        Do        Fr
         .         Spike-Gate  .      MVP-Demo   Review ADR-0001
Meilensteine: [M1 Spike 2026-12-18] [M2 MVP-Härtung] ...
Quellen: Linear (Milestones/Cycles) <-> Nextcloud-CalDAV (Sync, [OFFEN] Nextcloud noch nicht entschieden)
```

### 3.4 Prozess-/Workflow-Monitor [Extend]

```
Run-ID   Agent   Prozessschritt(BPMN-Ref)  Dauer   Retries  Status
r-9812   dev-1   Umsetzung (Sandbox)       4m12s   1        succeeded
r-9813   qm-1    QA & Security Gate        -       0        waiting HITL
Fehlerquote 7d: 3%   p95-Latenz: 18 s   Top-Fehler: Timeout Ollama (2)
```
- [FAKT] Keine Prozess-Engine im MVP (`research/05`, Option A): Quelle = Paperclip-Runs/Routines, BPMN nur als Referenz-ID. n8n-/BPMN-Engine-Daten erst nach Neubewertung (Trigger in `research/05`).

### 3.5 Finanzen & Token-/Compute-Observability [Adopt + Extend]

```
Monat 2026-12      Budget   Ist     Prognose
Gesamt (Cloud)     50,00    21,40   44,00   [#####-----]
Je Rolle:  dev 9,10 | ceo 7,20 | research 5,10
Je Modell: T0 qwen3.5:9b 1,2 Mio Tok (0 EUR, GPU 14 h) | T2 Frontier 0,9 Mio Tok
Router-Ersparnis vs. alles-Frontier: ca. 63 %   [Budget-Vorfälle: 0]
```
- Daten: Paperclip `cost_events`/`budget_policies`; `adc-core` Router liefert Modell/Tier/Tokens. Beträge sind Beispiele, keine Zusagen. Preise [VERALTET-RISIKO].

### 3.6 Security- & Compliance-Cockpit [Build]

```
Audit-Kette:  OK  (12.480 Einträge, letzter Check 12:00, Signatur Ed25519+ML-DSA)
Klassifizierungsverstöße 7d: 0 blockiert 2 | PQC-Status: Hybrid aktiv, Keys 41 d alt
Secret-Rotation fällig: LINEAR_TOKEN (in 5 d)    Scans: Dependency OK / Secret-Scan OK
Letzte Ereignisse:  12:04 BLOCK tool=email.send ohne Token (dev-1)   [Audit-Eintrag]
[Audit verifizieren]  [Export signiert]
```
- [FAKT] Paperclip-`activity_log` ist per SQL änderbar (PAPERCLIP_TEST §6), daher zeigt das Modul nur das ADC-Audit; Plattform-Events erscheinen als importierte Daten.
- PQC-Anzeige: [OFFEN] bis Crate-Auswahl (`research/06`) umgesetzt.

### 3.7 Second-Brain-Suche [Build, nach MVP]

```
[ Suche: "Entscheidung Orchestrator" ]   Modus: (o) hybrid ( ) Volltext ( ) Vektor
1. ADR-0001 Adopt/Fork/Build   0.91  Quelle: DECISIONS/ (Git, Commit abc123)
2. 02_ORCHESTRATOR_MATRIX.md   0.84
Treffer ohne Quelle werden als "unbelegt" markiert; Quarantäne-Notizen ausgegraut
```
- [EMPFEHLUNG] Iteration 1: nur Volltext über Markdown/Git; Vektorindex (`bge-m3`, pgvector) per eigenem ADR (ADR-0001 §3.1 Memory).

### 3.8 HITL-Inbox [Extend + Build, Kernmodul]

```
Offen (3)   Filter: risk [alle v]
+-------------------------------------------------------------+
| ADC-31  Release v0.1 in Staging      Risiko: HIGH (78)       |
| Agent: dev-1  Kosten: 0,40 EUR  Datenklasse: Internal       |
| Diff-Vorschau:  [+42 -7 in 3 Dateien]  Hash: 9f3a...        |
| Rollback-Plan: Snapshot vm-0412, Test bestanden (ja)        |
| Linear: Awaiting HITL   Approval-ID: A-0007                 |
| [Freigeben & signieren]  [Ablehnen + Grund]  [Rückfrage]    |
+-------------------------------------------------------------+
Selbstfreigabe durch den ausführenden Agenten: technisch gesperrt
```
- [FAKT] Freigabe nur von Hakan, signiertes Token an Hash des Diffs gebunden (ADR-0001 §3). Signieren: lokaler Schlüssel/Hardware-Token, [OFFEN] Auswahl in `research/06`.
- MVP: dieselben Felder als Linear-Issue-Template (`research/04` §4.4) plus CLI `adc approve <id>`; Web-Modul danach.

### 3.9 Multimodal [Build, optional]

```
Chat (Rolle: [pm-1 v], Datenklasse max: Internal)       [Mikro] [Vorlesen]
Du: Fasse ADR-0001 zusammen
pm-1: ... (Quelle: DECISIONS/ADR-0001)   Modell: T0 qwen3.5:9b
STT: lokal (whisper-Klasse, Modell [OFFEN] Messung)   TTS: lokal ([OFFEN] Lizenzprüfung)
Video: nicht im Scope bis eigener ADR
```
- GPU-Konflikt (10 GB VRAM): STT/TTS und LLM nicht gleichzeitig laden [ANNAHME], daher Scheduling im Router.

## 4. Datenfluss

```
Browser (Paperclip-UI + ADC-Plugin-UI) -> adc-core API (Policy, Audit, Token)
   adc-core -> Paperclip-API (nur lesen/ausführen), Linear (Spiegel), Ollama (Router)
```
Kein direkter Zugriff der UI auf die Paperclip-DB oder Linear-Tokens. [EMPFEHLUNG]

## 5. [OFFEN] / [ANNAHME]

- [OFFEN] Konkrete Paperclip-UI-Seiten und Plugin-SDK-UI-Slots (UI-Erweiterbarkeit) im Spike prüfen; Fallback: eigene schlanke React-Seite neben Paperclip.
- [OFFEN] Nextcloud/Obsidian-Anbindung (Module 3, 7) noch ohne ADR.
- [ANNAHME] Nur ein Nutzer (Hakan) im MVP, daher kein Rollen-RBAC im Dashboard.
