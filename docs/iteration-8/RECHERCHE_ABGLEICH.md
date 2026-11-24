# Abgleich: Recherche-Ordner `~/Downloads/Recherche_AI` gegen ADC

Stand 2026-11-24. Geprüft: vier Dateien (148 KB), davon drei Fassungen desselben Textes und eine
Kritik dazu.

| Datei | Was sie ist |
|---|---|
| `Perp_Research.md.odt` | Ausgangsfassung: Use Cases, SOTA-Stack, Harness, Architekturmuster, 90-Tage-Plan, KPIs |
| `KI-UseCases-Agent-Harness-Recherche.md` | erweiterte Fassung (Framework-Landschaft, korrigierte AI-Act-Fristen, mehr Fehlerquellen) |
| `deepseek_markdown_20261124_4e2455.md` | Korrektur-/Ergänzungsfassung mit Quellen (MCP-Spez 2026-07-28, Gartner-Zahlen, EU 2026/1744) |
| `Gem_Research.md.odt` | Kritik an der Ausgangsfassung (Hochrisiko-Pflichten, MCP-Berechtigungen, deterministische Assertions, SLMs) |

Inhaltlich ist das **eine** Recherche in vier Zuständen; der Erkenntnisgewinn steckt in den Deltas
von `deepseek_*` und `Gem_*`. Zahlen daraus (Gartner-Prognosen, Marktanteile) sind hier **nicht
gegengeprüft** und werden als solche behandelt.

## 1. Kurzantwort

Die **technische Harness-Seite** haben wir weitgehend aufgenommen – teils tiefer als die Recherche
(echte Audit-Kette, versiegelte Holdouts, Rollen-Erzwingung). Die **Produktseite** fehlt: Es gibt
keinen Katalog echter Unternehmensfälle, keine Prozess-KPIs, keinen Pilotplan. Genau das ist die
Lücke zu „wirkliche, reale Lösungen“.

## 2. Schon vorhanden (mit Beleg)

| Thema aus der Recherche | Stand in ADC | Beleg |
|---|---|---|
| Interne Wissensdatenbank und -assistenz | Obsidian-Vault in Git, indexiert, klassen­gefiltert, nur ueber den Broker | `ADR-0028`, `second-brain/`, `services/adc-core/src/brain.rs`, `broker.rs` |
| Prozesslandkarte und Ablaufsicht | BPMN 2.0 in Git, Camunda Modeler als Editor; bewusst keine Engine im MVP | `PROCESSES/*.bpmn`, `docs/iteration-0/research/05_PROZESS_ENGINE_UND_SECOND_BRAIN.md` §1.6 |
| Harness als Betriebsschicht (Identität, Tool-Gateway, Policy, Eval, Audit, HITL, Lifecycle) | vorhanden, in Betrieb | `ADR-0024`, `ADR-0029`, `services/adc-core/src/broker.rs`, `hitl/`, `audit/` |
| Audit-Log unveränderlich, jede Aktion nachvollziehbar | stärker als gefordert: Hash-Kette + Ed25519 + Anker | `verify` → `OK: 617 entries verified`, `docs/iteration-8/NACHTLAUF.md` |
| „KI schlägt vor, Mensch entscheidet", Freigabe mit Signatur | Passkey und Terminal-Token, Replay-Schutz | `ADR-0027`, seq 591/593, `docs/iteration-8/HOWTO_DEINE_PUNKTE.md` §1.7 |
| Identität + Least Privilege je Agent | Rollen aus `AGENTS/*.yaml`, im Broker erzwungen | `ADR-0029`, `services/adc-core/src/roles.rs` |
| Berechtigungen **vor** der Kontextzusammenstellung filtern | umgesetzt: Klassengrenze im Vektor-Index | `services/adc-core/src/brain.rs` (`class_rank <= ?`) |
| Datenklassen + Local-First-Routing | 5 Klassen, T0-only erzwungen, Cloud-Tiers hart aus | `ADR-0025`, `router/mod.rs` (`EXTERNAL_TIERS_ACTIVE = false`) |
| Modellwahl je Rolle, kleine Modelle für Routing | entschieden und gemessen (Dauerlast 60 min je Modell) | `ADR-0031` |
| Prompt-Injection als Datenrisiko | Klassifizierer behandelt Text als Daten, eigenes `rule_injection_marker`; Fence-Befund dokumentiert | `classify.rs`, `KLASSIFIZIERER_FENCE.md` |
| Evaluierung: Golden Sets, Regression, Gate | versiegelte Holdouts H14–H18, Sicherheits-Gate, RSI-Loop mit gepinntem Gate | `HOLDOUT17_ERGEBNIS.md`, `RSI.md` |
| MCP als Integrationsstandard, Spez 2026-07-28 | **analysiert**, nicht implementiert | `docs/iteration-0/research/02_ORCHESTRATOR_MATRIX.md` §5.1 |
| EU AI Act, gestaffelte Fristen (Anhang III 2027-12-02, Anhang I 2028-08-02) | aufgenommen, inkl. `[OFFEN]` gegen EUR-Lex | `docs/iteration-0/research/06_SICHERHEIT_KRYPTO_MATRIX.md` §11.4 |
| Latenz je Modellaufruf | im Audit enthalten (`ms`), zusätzlich Dauerlastmessung | `router/mod.rs` `audit_call` |
| Prompt-/Tool-Versionierung, Fehlerkultur, Change Management | teilweise: `Gebrauchsanweisung.md`, `BETRIEB_BROKER.md` | `docs/GEBRAUCHSANWEISUNG.md` |

## 3. Echte Lücken

### L1 – Kein Katalog echter Unternehmensfälle, keine Prozess-KPIs (größte Lücke)

Die Recherche nennt acht Use-Case-Familien mit Nutzenlogik. Im Repo gibt es keinen einzigen
Unternehmensfall mit Eingaben, Ausnahmen, KPI und Owner. Was heute läuft, sind Ad-hoc-Aufgaben
(Wetter, Kurse, Zusammenfassungen) – nützlich, aber kein Geschäftsprozess.

Beleg: `grep -ril "Eingangsrechnung\|Service-Triage\|Angebotsassistent" docs/` findet nur
Holdout-Texte, keine Produktdokumentation.

**Folge:** Wir können nicht sagen, welchen Prozess wir verbessern, also auch nicht, ob es wirkt.

### L2 – Agentische Kennzahlen fehlen (nur Klassifizierung wird gemessen)

Gemessen wird die Datenklasse (Holdouts, Gate, Unterschreitungen). Nicht gemessen: Aufgabenerfolg,
Akzeptanzrate der Entwürfe, Eskalationsquote, Abbruch-/Schleifenrate, Zeit je Vorgang.

Beleg: `tests/benchmark/` enthält nur `cases_classify*`, `cases_toolcall.jsonl`, `gate_classify.py`.

**Folge:** Ein Pilot könnte nicht belegen, dass er hilft – genau der Punkt, an dem KI-Projekte
scheitern („Nutzerzufriedenheit" statt Prozesswirkung).

### L3 – Tool-Schicht ist nicht MCP-fähig und hat keine Risikoklassen

Der Broker vermittelt Credentials und prüft Rollen; es gibt aber keinen MCP-Server/-Client und keine
versionierte Tool-Registry mit Risikoklasse (lesen/schreiben/freigabepflichtig). `allowed_tools` steht
in den YAMLs, wird im laufenden Paperclip-Pfad aber nicht erzwungen (dokumentiert in `ADR-0029` §4).

Beleg: `grep -rn mcp services/ infrastructure/` → kein Treffer außer Dokumentation.

**Folge:** Anbindung an Kunden-IT (CRM, ERP, ITSM, DMS) wäre heute Sonderarbeit je System.

### L4 – Wissensschicht ist rein vektoriell

Hybridsuche (BM25 + Vektor), Reranking und Knowledge Graph fehlen; die Klassengrenze ist dagegen
schon sauber vorgeschaltet. Für interne Assistenz ist das der wichtigste technische Ausbau.

### L5 – Kosten/Token je Vorgang nicht erfasst

`model_call` enthält Modell, Endpoint, Größen, Dauer und Fehler – aber keine Token-Zahl. Bei T0 ist
das heute 0 EUR, deshalb unkritisch; sobald ein Cloud-Tier aktiv wird, ist es die Voraussetzung für
das Budget-Gate (`ADR-0029` nennt die fehlende Budget-Erzwingung selbst).

### L6 – Entscheidung „eigener Harness statt Framework" ist nicht dokumentiert

Die Recherche vergleicht acht Orchestrierungsframeworks. ADC hat bewusst keinen davon genommen –
aber es gibt keine ADR, die das begründet. Für Kunden und für die eigene Nachvollziehbarkeit fehlt
der Satz „warum nicht LangGraph".

### L7 – Betriebsseite für Fremdnutzung fehlt

Kein Onboarding, keine Rollen-/Rechteübergabe an ein Unternehmen, kein Betriebshandbuch für einen
zweiten Mandanten, keine Angabe zu Aufbewahrung/Löschung im Kundensinn. `ADR-0025`/`ADR-0029` regeln
ADC intern, nicht den Kundenfall.

## 4. Was wir bewusst **nicht** übernehmen

- **Orchestrierungsframeworks** (LangGraph, CrewAI, MAF, ADK): ADC hat eine eigene, kleine
  Steuerung mit erzwungener Klassengrenze. Ein Framework würde die Sicherheitslogik verwässern und
  den Prüfmaßstab verschieben. Stattdessen: ADR-0032 als Begründung (L6).
- **Knowledge Graph jetzt**: ohne echte Domänendaten ist er Modellbau ohne Nutzen.
- **LLM-as-Judge als Hauptmaßstab**: Wir haben mit den Holdouts gesehen, wie schnell man auf den
  eigenen Prüfstil optimiert. Judge nur als Zusatzsignal, nie als Gate.
- **Agent Sprawl / Universalagent**: widerspricht dem dokumentierten Grundsatz „ein enger Workflow".

## 5. Vorschläge, priorisiert

| Prio | Was | Aufwand | Risiko | Warum jetzt |
|---|---|---|---|---|
| **P1** | Use-Case-Katalog mit 3 Piloten, je KPI, Ausnahmen, AI-Act-Einstufung, benötigten Schnittstellen | 1 Tag Doku | keins | Ohne Fall kein Projekt; `USE_CASE_KATALOG.md` liegt bei |
| **P2** | Erweiterung der Messung auf Aufgabenerfolg (Akzeptanzrate, Eskalationsquote, Dauer je Vorgang) im Worker-Pfad, ohne neues Gate | 2–3 Tage | niedrig, additiv | macht L2 belegbar, nutzt vorhandene Audit-Events |
| **P3** | Tool-Registry mit Risikoklasse + Erzwingung von `allowed_tools` im laufenden Pfad | 3–5 Tage | mittel (bricht evtl. Demo-Agenten) | Voraussetzung für Kunden-IT, schließt L3 halb |
| **P4** | MCP-Server für `brain.search` und `adc-core classify` (nur lesend, mit Klassengrenze) | 3–5 Tage | mittel | Macht ADC anschlussfähig, ohne die Sicherheitslogik aufzugeben |
| **P5** | Hybridsuche + Reranking in `brain.rs` | 3–4 Tage | niedrig | direkt spürbare Qualität beim Wissenstest |
| **P6** | Token-Zählung in `model_call` (Vorbereitung Budget) | 0,5 Tag | keins | billig, solange niemand davon abhängt |

Reihenfolge-Empfehlung: **P1 → P2 → P3 → P4**, P5/P6 nach Bedarf. P1 ist reine Dokumentation und
sollte sofort passieren; P2 macht den ersten Piloten überhaupt beurteilbar.

## 6. Was die Recherche anders sieht als wir (bewusst)

- Sie empfiehlt einen **Framework-Start**; wir haben den Harness selbst gebaut, weil die
  Klassengrenze und die Audit-Kette nicht in ein fremdes Framework passen. Das ist eine bewusste
  Abweichung, keine Lücke – braucht aber die ADR (L6).
- Sie setzt **MCP als gegeben**; wir haben es analysiert und bewusst zurückgestellt, solange es
  keinen Kundenanschluss gibt. Mit P4 holen wir es nach.
- Sie nennt **„70 % scheitern bis 2029"** als Anker. Für uns ist die nützlichere Zahl die eigene:
  0 von 3 Piloten existieren. Das ist die ehrliche Ausgangslage.

## 7. Nächster Schritt

`USE_CASE_KATALOG.md` (P1) ist angelegt: drei Piloten mit Eingaben, Ausnahmen, KPI, AI-Act-Einstufung
und einer ehrlichen Spalte „was ADC dafür noch fehlt". Danach entscheidet Hakan, welcher Pilot
zuerst gemessen wird.

## 8. Nachtrag 2026-11-24 (nach Rückfrage: Obsidian, BPMN, MCP)

Drei Punkte waren im Abgleich zu grob oder falsch gewichtet:

1. **Obsidian war nicht vergessen, aber unterbeleuchtet.** Der Vault ist die interne
   Wissensdatenbank (`second-brain/`, `ADR-0028`), indexiert mit `bge-m3` in SQLite, Suche
   ausschließlich über den Broker mit Klassengrenze vor dem Laden. Pilot A im Use-Case-Katalog
   baut darauf auf; die fehlende Hybridsuche (L4) bleibt der technische Ausbau.
2. **BPMN/Camunda ist entschieden, aber ohne KPI-Anbindung.** `ADR-005` (in
   `docs/iteration-0/research/05_...`) legt fest: BPMN in Git, Camunda Modeler als Editor, keine
   Engine im MVP. Was fehlte, war die Verbindung von Prozessschritt zu Kennzahl – jetzt
   `PROCESSES/kpis.json` mit Prüfskript in der CI.
3. **MCP war wirklich nicht da** – nur analysiert und in `AGENTS/README.md` als `[OFFEN]`
   geführt. Jetzt gibt es einen read-only MCP-Server (`infrastructure/vm/adc_mcp_server.py`)
   für `brain.search`, `brain.read` und `classify`, mit Rollen-/Klassengrenze aus der Umgebung.
   E2E in der VM belegt (Audit 614 → 617, `verify` OK). Details: `MCP_UND_KPIS.md`.

Damit sind L1 (Katalog), L2 (Prozess-KPIs), L3 (MCP, halb) und L6 (Begründung unten) adressiert.
Offen bleiben: Tool-Registry und `allowed_tools`-Erzwingung im laufenden Pfad (P3), Hybridsuche
(P5), Token-/Kostenmessung (P6), Fremdmandanten-Betrieb (L7) und der erste gemessene Pilot.
