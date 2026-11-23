# ADC – Zielarchitektur (Iteration 0, Entwurf)

Status: aktiv (Iteration 8 umgesetzt; ADR-0001 und ADR-0025–0031 `accepted`, ADR-0024 Prototyp). Grundlage: [ANNAHME] ADR-0001 Option D2 (Paperclip + `adc-core` in Rust), Ollama auf dem Host (Tier 0), Linear als Spiegel per Gateway, keine Prozess-Engine im MVP. Quellen: `DECISIONS/ADR-0001-adopt-fork-build.md`, `docs/iteration-0/research/03_MODELL_ROUTING_MATRIX.md`, `05_PROZESS_ENGINE_UND_SECOND_BRAIN.md`, `06_SICHERHEIT_KRYPTO_MATRIX.md`, `ADC_Master_Prompt.md`.
Mermaid-Validierung: [OFFEN] `mmdc` ist nicht installiert; Syntax manuell geprüft (nur einfache Knoten/Kanten, keine Sonderzeichen in Labels). Vor `accepted` mit `mmdc` oder GitHub-Renderer prüfen.

Leitprinzip [EMPFEHLUNG]: **Durchsetzung außerhalb der Plattform.** Paperclip verwaltet, `adc-core` erzwingt. Jeder Seiteneffekt (Tool, Modell, Kosten, Schreibzugriff) läuft über `adc-core`.

## 1. Architekturübersicht

MVP-Dienste (Einfachheits-Gate, max. 3): Paperclip, `adc-core`, Ollama. Linear ist externer SaaS, Sandbox ist Werkzeug (rootless Podman).

```mermaid
flowchart TB
  Hakan["Hakan - Owner"]
  subgraph VM["QEMU-VM - ADC-Plattform"]
    PC["Paperclip - Control Plane: Org, Scheduler, Dashboard"]
    subgraph CORE["adc-core - Rust - Security Boundary"]
      PDP["Policy Decision Point - deny by default"]
      ROUTER["Model Router"]
      BROKER["Tool-Broker und MCP-Gateway"]
      HITL["HITL-Gate und Token-Pruefung"]
      AUDIT["Audit-Log - Hash-Kette, Hybrid-Signatur"]
      LBR["Linear-Bridge"]
    end
    SBX["Sandbox je Agent - rootless Podman"]
    MEM["Memory - Markdown in Git, Quarantaene"]
  end
  subgraph HOST["Host - RTX 3080 10 GB"]
    OLL["Ollama - Tier 0"]
  end
  OR["OpenRouter - Tier 1 und 2"]
  LIN["Linear - Spiegel und HITL-Inbox"]

  Hakan --> PC
  Hakan --> LIN
  PC --> PDP
  PC --> SBX
  SBX --> BROKER
  BROKER --> PDP
  BROKER --> MEM
  PDP --> ROUTER
  PDP --> HITL
  ROUTER --> OLL
  ROUTER --> OR
  HITL --> LBR
  LBR --> LIN
  PDP --> AUDIT
  ROUTER --> AUDIT
  BROKER --> AUDIT
```

## 2. Datenfluss Datenklasse nach Router

Regeln aus `03_MODELL_ROUTING_MATRIX.md` §1 [EMPFEHLUNG], fail-closed: fehlt die Klassifizierung oder ist Ollama down, wird nicht auf extern ausgewichen, sondern der Auftrag wartet bzw. eskaliert.

```mermaid
flowchart TD
  REQ["Modell-Anfrage vom Agenten"] --> CLS{"Datenklasse gesetzt?"}
  CLS -- nein --> DENY["Ablehnen und Audit - fail closed"]
  CLS -- ja --> DC{"Datenklasse"}
  DC -- Secret --> NOLLM["Kein LLM - nur deterministische Verarbeitung"]
  DC -- "Confidential oder Restricted" --> T0["Tier 0 - Ollama lokal"]
  DC -- Internal --> T0
  DC -- Public --> CAP{"Kosten-Cap und Allowlist ok?"}
  T0 --> ESC{"Externe Eskalation noetig?"}
  ESC -- nein --> OUT["Antwort"]
  ESC -- "ja, Confidential oder Restricted" --> H["HITL-Freigabe je Vorgang"]
  ESC -- "ja, Internal" --> POL{"Policy-Freigabe, zdr=true, Rollen-Clearance?"}
  H -- genehmigt --> CAP
  H -- abgelehnt --> DENY
  POL -- ja --> CAP
  POL -- nein --> DENY
  CAP -- nein --> HT["Abbruch und HITL-Ticket"]
  CAP -- "ja, Public" --> T1["Tier 1 - Free und Low-Cost, nur Public"]
  CAP -- "ja, Qualitaetseskalation" --> T2["Tier 2 - Frontier, zdr=true"]
  T1 --> OUT
  T2 --> OUT
  OUT --> AUD["Audit-Eintrag - Prompt-Hash, Modell, Kosten"]
  NOLLM --> AUD
  DENY --> AUD
```

## 3. HITL-Freigabe-Sequenz

Stufen H0 bis H4 siehe `06_SICHERHEIT_KRYPTO_MATRIX.md`. Hier der Pfad einer freigabepflichtigen Aktion (H2/H3). Selbstfreigabe durch Agenten ist technisch ausgeschlossen.

```mermaid
sequenceDiagram
  participant A as Agent in Sandbox
  participant B as adc-core Tool-Broker
  participant P as adc-core PDP
  participant L as Linear-Bridge
  participant H as Hakan
  participant U as Audit-Log
  A->>B: Tool-Aufruf anfordern
  B->>P: Policy pruefen
  P-->>B: freigabepflichtig
  B->>U: Antrag protokollieren
  B->>L: Freigabe-Ticket mit Risiko, Kosten, Rollback-Plan
  L->>H: Benachrichtigung
  H->>L: Entscheidung mit Passkey
  L->>B: Entscheidung
  B->>B: Signiertes Freigabe-Token pruefen
  alt genehmigt und Token gueltig
    B->>A: Aktion ausfuehren
    B->>U: Ausfuehrung protokollieren
  else abgelehnt oder Token ungueltig
    B->>A: Verweigert
    B->>U: Ablehnung protokollieren
  end
```

[ANNAHME] Linear ist nur Transport und Spiegel; maßgeblich ist das von `adc-core` geprüfte signierte Token, nicht der Linear-Status.

## 4. Komponenten

**Control Plane (Paperclip).** [EMPFEHLUNG] Org/Rollen, Scheduler (Heartbeat/Routines), Run-Verwaltung, Dashboard, Plattform-Budgets als erste Bremse. Gilt als nicht vertrauenswürdig für Sicherheitsentscheidungen; keine Schreibzugriffe auf die Plattform-DB, Integration über Plugin-SDK/Adapter, gepinnte Version, dünne Schicht (ADR-0001 §3.3). Rollenschema (YAML in Git) ist Quelle der Wahrheit.

**Model Router (`adc-core`).** [EMPFEHLUNG] Schlanker eigener Policy-Router (kein LiteLLM im MVP): Datenklasse nach Tier, Cap-Prüfung (Integer-Mikro-EUR, härter als Plattform-Budgets), Endpoint-Allowlist, Failover nur zu gleich oder strenger klassifizierten Endpoints, Audit je Aufruf. Tier 0 Ollama (Standard `gemma4:e4b`, Rollenmodelle laut ADR-0031, ein Chat-Modell im VRAM), Tier 1 nur `Public`, Tier 2 OpenRouter mit `provider.zdr=true`. Bindung von Ollama nur an die Bridge-IP, nftables erlaubt nur die VM.

**MCP Memory Bus.** [ANNAHME] Agenten greifen auf Memory und Tools ausschließlich über das MCP-Gateway im Tool-Broker zu (RBAC statisch, ABAC zur Laufzeit: `data_class`, `model_tier`, Budget). MVP-Memory = Markdown in Git (Obsidian-kompatibel) mit Quellenpflicht und Quarantäne für neue Einträge; pgvector in vorhandener Postgres per späterem ADR, Embedding `bge-m3` (lokal) [EMPFEHLUNG]. Kein eigener Memory-Dienst im MVP. Details MCP-Spezifikation: [OFFEN] Abgleich Gateway-Design mit aktueller MCP-Spec in Iteration 1.

**SOTA-Loop.** [ANNAHME] Agenten scannen periodisch Quellen (SOTA, Fehlerraten, Kosten) und **schlagen** Verbesserungen vor; Test in Sandbox; Übernahme nur nach HITL durch Hakan. Keine selbständige Änderung von Policies, Berechtigungen oder Prompts mit Produktionswirkung (Master-Prompt §2). Vorschläge landen als Linear-Ticket (Spiegel) plus Git-Branch, nie direkt auf `main`.

**PQC-Security-Boundary.** [EMPFEHLUNG] Grenze = `adc-core` (PDP deny-by-default, Audit, Sandbox-Launcher). Kein Klartext-Secret im Agentenpfad; MVP-Secrets per SOPS+age (Dateiformat, kein Dienst). PQC nur mit geprüften Crates, keine Eigenkrypto: Audit-Signaturen Ed25519 + ML-DSA (dual), SLH-DSA für Langzeit-Anker, Backup/Inter-Node-KEM hybrid X25519+ML-KEM, TLS 1.3. Sandbox: rootless Podman, `cap_drop=ALL`, `no-new-privileges`, kein Docker-Socket, Egress-Allowlist je Datenklasse (Lehren aus Trinity/Paperclip-Tests F1–F7). Konkrete Crates: [OFFEN] (siehe `06_*`).

**HITL-Governance.** [EMPFEHLUNG] Stufen H0 (frei) bis H4 (für Agenten verboten): H3 = Passkey-Step-up + Cooling-off für Zahlung, Löschung, Rechte-/Policy-Änderung, Deklassifizierung, Confidential an Tier 1/2, neue Agentenrolle. Freigabe-Token von Hakan signiert, an Aktion/Parameter/Ablauf gebunden; Selbstfreigabe verboten; Kill-Switch. Alle Entscheidungen im Hash-verketteten Audit-Log.
