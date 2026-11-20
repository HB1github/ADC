# PROCESSES: BPMN-Prozesslandkarte

Quelle der Wahrheit sind die `.bpmn`-Dateien (BPMN 2.0 XML inkl. `bpmndi`). Die Mermaid-Grafik unten ist nur eine abgeleitete Vorschau und nie Quelle. Keine n8n-Workflows im MVP (ADR-005).

| Datei | Inhalt |
|---|---|
| `adc_master_process.bpmn` | Pool "ADC Agent-Plattform" mit 9 Lanes (Hakan, CEO-Agent, Research, Projektmanagement, Entwicklung, QM & Testing, Admin & Security, Second Brain, Operations). 36 Knoten, 36 Flows. |
| `hitl_approval.bpmn` | Wiederverwendbarer Unterprozess HITL-Freigabe, vom Master per `callActivity` (`Process_HITL_Approval`) aufgerufen. 3 Lanes. |
| `validate_bpmn.py` | Prüfskript (Flow-Referenzen, Shape/Edge je Element). |

## Prozessbeschreibung

1. **Idee/Signal**: manueller Start (Idee) oder Timer-Start (wöchentlicher SOTA-Scan, `R/P7D`, [ANNAHME]). Triage durch CEO-Agent, Gateway "Relevant?" (nein: verworfen).
2. **Research**: Research & Innovation sammelt Evidenz mit Quellen und Optionenvergleich.
3. **Entscheidung (ADR/HITL)**: CEO-Agent erstellt den ADR-Entwurf; `callActivity` HITL-Freigabe. Boundary-Timer 48 h (nicht unterbrechend) löst Erinnerung und Eskalationsende "HITL überfällig" aus. Gateway: Freigegeben / Änderungen (zurück zu Research) / Abgelehnt.
4. **Projekt (Linear)**: Projektmanagement legt Projekt, Epics und Issues an.
5. **Umsetzung (Sandbox)**: Entwicklung arbeitet isoliert ohne Produktionsrechte.
6. **QA & Security Gate**: Tests/Simulation, dann parallel QM-Prüfung und Security-Scan (Parallel-Gateways), Gate "bestanden?" (nein: Nacharbeit in Sandbox).
7. **Release**: Human Task "Release-Entscheidung" (Hakan), dann Canary-Rollout, Timer-Event 24 h Beobachtung, Gateway "Canary gesund?" (nein: Rollback plus Eskalation "Incident an Hakan"; ja: Produktion).
8. **Betrieb & Telemetrie**: Operations überwacht; Boundary-Escalation "Anomalie" (nicht unterbrechend) eskaliert Incident.
9. **Kontinuierliche Verbesserung**: Second Brain pflegt Lessons Learned, Decision Log, Memory; Research überführt Learnings in SOTA-Scan/Backlog. Neue Signale starten den Prozess neu.

Zustandsmaschine pro Arbeitspaket (Master-Prompt): `Backlog → Spec → Design → Sandbox-Test → Security/Quality-Gate → Canary → Produktion → Telemetrie/Lessons Learned`.

## Prüfung

```bash
cd PROCESSES
xmllint --noout *.bpmn && python3 -I validate_bpmn.py *.bpmn
```

- [FAKT] Beide Dateien wohlgeformt (`xmllint`), alle `sequenceFlow`-Referenzen aufgelöst, jedes Flow-Element, jede Lane und jeder Flow hat Shape/Edge (Stand 2026-11-20).
- [FAKT] `adc_master_process.bpmn` wurde am 2026-11-20 im Camunda Modeler 5.42.0 (MIT) geöffnet und von Hakan geprüft: Diagramm wird korrekt angezeigt, kleine Überlappungen bei Beschriftungen (kosmetisch, akzeptiert). Der Modeler-Indexer meldet `Not a Camunda 8 BPMN file`: erwartet, da reines BPMN 2.0 ohne Zeebe-Attribute (ADR-005).
- [OFFEN] `hitl_approval.bpmn` im Modeler nicht geprüft.
- [OFFEN] `isExecutable="false"`; Zeitwerte (48 h, 24 h, 7 Tage, Wochenzyklus) sind [ANNAHME], keine Engine-Anbindung festgelegt.
- [OFFEN] Escalation-Codes (`ADC-HITL-OVERDUE`, `ADC-INCIDENT`) und Signatur-Algorithmus (PQC) sind Platzhalter bis zum jeweiligen ADR.

## Mermaid-Vorschau (abgeleitet, nur Vorschau)

```mermaid
flowchart LR
  S1([Idee / Signal]) --> T[Triage]
  S2([Timer: SOTA-Scan]) --> T
  T --> G1{Relevant?}
  G1 -- nein --> X1([verworfen])
  G1 -- ja --> R[Research]
  R --> ADR[ADR-Entwurf]
  ADR --> H[[HITL-Freigabe]]
  H -. 48h .-> REM[Erinnerung] --> E1([Eskalation])
  H --> G2{Entscheidung?}
  G2 -- Änderungen --> R
  G2 -- abgelehnt --> X2([archiviert])
  G2 -- freigegeben --> L[Linear: Projekt/Issues]
  L --> SB[Umsetzung Sandbox]
  SB --> TS[Tests/Simulation]
  TS --> P1((+))
  P1 --> QM[QM-Prüfung]
  P1 --> SEC[Security-Scan]
  QM --> P2((+))
  SEC --> P2
  P2 --> G3{Gate bestanden?}
  G3 -- nein --> SB
  G3 -- ja --> RD[/Release-Entscheidung: Hakan/]
  RD --> G4{Freigegeben?}
  G4 -- nein --> X3([gestoppt])
  G4 -- ja --> C[Canary]
  C --> W((24h)) --> G5{gesund?}
  G5 -- nein --> RB[Rollback] --> E2([Incident-Eskalation])
  G5 -- ja --> PR[Produktion]
  PR --> TM[Betrieb & Telemetrie]
  TM -. Anomalie .-> E3([Incident-Eskalation])
  TM --> LL[Lessons Learned / Memory]
  LL --> CI[Kontinuierliche Verbesserung]
  CI --> END([Zyklus abgeschlossen])
```

[OFFEN] Mermaid-Syntax nicht mit `mmdc` validiert.
