# ROADMAP ADC

Stand 2026-11-23 · Status: aktiv (Iteration 8 abgeschlossen; ADR-0001/0031 `accepted`) · Verantwortlicher: Hakan
Basis: `DECISIONS/ADR-0001-adopt-fork-build.md` (Option D2: Paperclip + `adc-core`, Spike-Gate §7), `docs/iteration-0/research/03_MODELL_ROUTING_MATRIX.md`, `04_LINEAR_EVALUIERUNG.md`, `05_PROZESS_ENGINE_UND_SECOND_BRAIN.md`, `docs/iteration-0/OLLAMA_FREIGABEPLAN.md`, `docs/iteration-0/DASHBOARD_KONZEPT.md`.

[ANNAHME] Arbeitsgrundlage: D2, Ollama auf dem Host (installiert 0.40.16, gehärtet: nur Loopback, KEEP_ALIVE=5m, MAX_LOADED_MODELS=1, NO_CLOUD=1; Modelle `gemma4:e4b`/`qwen3.5:4b`/`bge-m3` geladen, ADR-0031 Option B; VM-Zugriff über 10.0.2.100), Plattform in der QEMU-VM, keine Prozess-Engine im MVP, Linear als Spiegel (Freigabe-Wahrheit im ADC-Core). Kapazität: 1 Person (Hakan, Teilzeit-/Abendbetrieb) plus Agentenunterstützung; alle Personentage (PT) sind [ANNAHME] ohne Messbasis und tendenziell zu knapp (Faktor 1,5 Puffer eingerechnet).

## 1. Quartals-Roadmap (ab Q4/2026)

| Quartal | Ziel | Lieferobjekte | Exit-Kriterium |
|---|---|---|---|
| Q4/2026 (bis 2026-12-31) | 2-Wochen-MVP + Spike-Gate | Repo-Struktur, Schemas, Audit-Kern, HITL via Linear, 1-2 Agenten read-only, Ollama-Routing; Spikes ADR-0001 §7 | ADR-0001 `accepted` oder Wechsel D1/C (Review 2026-12-18) |
| Q1/2027 | Härten + Isolation | Sandbox-Launcher (rootless Podman in der VM), Broker für Seiteneffekt-Tools, Egress-Allowlist, Linear-Bridge (Polling), Export/Rollback-Routine, erste 3-5 Agenten | Isolation- und Broker-Spike bestanden, Rollback-Test grün, noch keine Außenwirkung ohne HITL |
| Q2/2027 | Dashboard-Module + Wissen | HITL-Inbox-Web-UI, Security-Cockpit, Finanzen-Ansicht, Markdown/Git-Memory mit Volltext; Tier-1/2-Routing nur Klasse `Public`/freigegeben | Hakan nutzt Inbox täglich; Kosten-/Budgetanzeige stimmt mit Paperclip überein |
| Q3/2027 | Erweiterung | Kalender/Milestones-Sync, Vektorsuche (eigener ADR), PQC-Hybridsignatur produktiv, 10 Agenten | Zweiter Review ADR-0001 (3-Monats-Rhythmus), Neubewertung Prozess-Engine (Trigger `research/05`) |
| Q4/2027 | Betrieb + Optionales | Multimodal (STT/TTS lokal), Canary/Prod-Release-Prozess, Backup-Restore-Test quartalsweise | Kontinuierlicher Betrieb ohne ungeplante Eingriffe über 1 Quartal |

[EMPFEHLUNG] Jede Quartalsgrenze ist ein Review mit Go/No-Go durch Hakan; Scope-Kürzung vor Terminverschiebung. Quartale ab Q2/2027 sind grobe Planung [ANNAHME] und werden nach dem Spike neu geschätzt.

## 2. Zwei-Wochen-MVP

Zeitfenster [ANNAHME]: 2026-11-30 bis 2026-12-11 (10 Arbeitstage), Puffer bis zum ADR-Review 2026-12-18. Voraussetzung: Freigabe der Ollama-Installation (Hakan) und der VM-Spike-Aktionen (ADR-0001 §8 Punkt 3).

Nicht-Ziele: keine produktiven Außenwirkungen (kein E-Mail-/Posting-/Zahlungs-/Deploy-Aufruf), keine Prozess-Engine, kein Trinity, kein Web-Dashboard-Eigenbau, kein Tier-2-Cloud-Modell mit Echtdaten, keine Schreibzugriffe auf Produktivsysteme.

### 2.1 Arbeitspakete

| ID | Arbeitspaket | Inhalt | PT [ANNAHME] | Abhängig von |
|---|---|---|---|---|
| WP1 | Repo-Struktur | Layout laut Master-Prompt Punkt 8 (`DECISIONS/`, `AGENTS/`, `SECURITY/`, `services/`, `infrastructure/`, `tests/`, `.github/workflows/`), Lint/CI-Gerüst, `CODEOWNERS` | 0,5 | - |
| WP2 | Policy- und Rollen-Schemas | JSON-Schema + YAML-Beispiele: Rolle (Tools, Verbote, Datenklasse, Tier, Budget), Policy (Datenklasse x Tier x Aktion), Validierung per Test | 1,5 | WP1 |
| WP3 | Audit-Log (`adc-core`, Rust) | Append-only (SQLite/WAL), Hash-Kette SHA-256, Signatur Ed25519 (geprüftes Crate), `verify`-CLI, Manipulationstest; PQC-Hybrid (ML-DSA) nur als Schnittstelle, Umsetzung Q1/2027 | 3,0 | WP1 |
| WP4 | HITL-Inbox als Linear-Workflow | Team "ADC", Statusmodell und Labels (`research/04` §4.2/4.4), Issue-Template (Risiko, Kosten, Rollback, Diff-Hash), Polling-Bridge 60 s (nur lesen + Kommentar/Status über Gateway), CLI `adc approve` mit Signatur, Selbstfreigabe-Sperre | 3,0 | WP3, Linear-Sandbox-Workspace |
| WP5 | Lokales Ollama-Routing | Ollama-Install (Host, `OLLAMA_NO_CLOUD=1`), Modelle laut Freigabeplan (`qwen3.5:9b`, `qwen3.5:4b`, `bge-m3`), Router-Modul in `adc-core` (Datenklasse -> nur Tier 0), Audit je Aufruf | 2,0 | WP2, WP3, Freigabe Ollama |
| WP6 | 1-2 Agenten read-only | Paperclip in der VM (pinned), 2 Agenten (z. B. `research`, `qm`) per `process`/`http`-Adapter gegen Ollama, nur Lese-Tools, Ergebnis als Linear-Kommentar/Markdown | 2,0 | WP4, WP5 |
| WP7 | Spike-Teil und Abnahme | Ollama-Spike, Telemetrie/Egress-Prüfung, Export/Rollback-Test (ADR-0001 §7 Nr. 4-6), Demo-Durchlauf, Abnahmeprotokoll | 2,0 | WP6 |
| | Summe | | **14,0 PT** | |

Kapazitätsabgleich [ANNAHME]: 14 PT passen nur in 10 Arbeitstage, wenn ca. 1,4 produktive Einheiten pro Tag erreicht werden (Agentenunterstützung). Bei 1 Person ohne Agentenhilfe realistisch 3 Wochen. [EMPFEHLUNG] Bei Engpass WP7-Teile und PQC-Schnittstelle streichen, nicht WP3/WP4.

### 2.2 Abhängigkeitsfolge

```
WP1 -> WP2 -> WP5 ----\
  \-> WP3 -> WP4 ------> WP6 -> WP7
        \--------------/
```
Kritischer Pfad: WP1 -> WP3 -> WP4 -> WP6 -> WP7.

### 2.3 Gates

**Spike-Gate (ADR-0001 §7)**, im MVP abgedeckt bzw. offen:

| Spike | Im MVP? | Status |
|---|---|---|
| 1 Isolation (rootless Podman, Egress-Allowlist) | nein, Q1/2027; im MVP nur read-only-Agenten ohne Schreib-Tools | [OFFEN] |
| 2 Broker (Token nötig, Audit) | Kernteil: Token-Prüfung für Linear-Schreibpfad (WP4); voller Tool-Broker Q1/2027 | [OFFEN] |
| 3 Paperclip-Rest-Tests (`authenticated`, Cross-Tenant, DNS-Rebinding) | ja, in WP6/WP7 | [OFFEN] |
| 4 Ollama-Spike | ja, WP5/WP7 | [OFFEN] |
| 5 Export/Rollback | ja, WP7 | [OFFEN] |
| 6 Telemetrie/Egress | ja, WP7 | [OFFEN] |
| 7 Lizenz-Rest | ja, vor WP6, 0,5 PT in WP7 enthalten | [OFFEN] |

[FAKT] Bestehen 1-3 nicht, greift Exit-Kriterium 1: Hakan entscheidet zwischen D1 (Gate-Ausnahme) und C (ADR-0001 §7). Da Spike 1 im MVP nicht läuft, bleibt der ADR bis Q1/2027 `proposed` [EMPFEHLUNG]; der MVP ist damit nur read-only zulässig.

**Benchmark-Gate Ollama** (vor WP6-Abnahme, in der VM-/Host-Konfiguration Hardware i9-11900F, 31 GB RAM, RTX 3080 10 GB):

| Messung | Schwelle [ANNAHME] | Bei Verfehlung |
|---|---|---|
| `ollama ps`: 100 % GPU für `qwen3.5:9b`, VRAM-Spitze bei 16K Kontext | <= 9,0 GiB, kein CPU-Offload | Kontext senken, sonst Fallback `qwen3:8b` |
| Durchsatz Generierung (`qwen3.5:9b`) | >= 30 Tokens/s [ANNAHME, ohne Messbasis] | `qwen3.5:4b` für Hilfsaufgaben, Rolle nachziehen |
| Zeit bis erstes Token (kalt/warm) | <= 15 s / <= 2 s | Keep-alive konfigurieren |
| Tool-Calling-Treffer (20 Testfälle aus Rollen-Schema, gültiges JSON) | >= 90 % | Prompt/Schema vereinfachen, sonst Rolle auf Tier 1/2 nur für `Public` |
| Klassifizierungs-Gate (`qwen3.5:4b`) auf 50 gelabelte Beispiele | >= 95 % Recall für `Confidential/Restricted`, 0 Fehlrouting nach extern | Policy greift konservativ (unklar = lokal/Blockade) |
| Deutsch-Qualität (10 Aufgaben, manuelle Bewertung durch Hakan) | akzeptabel (Ja/Nein) | Modellwechsel prüfen, [OFFEN] |
| Stabilität: 1 h Dauerlast, 0 OOM/Abstürze | 0 | Modell verkleinern |

Messwerte werden in `research/03_MODELL_ROUTING_MATRIX.md` nachgetragen. Modelle und Tags sind vor dem Pull real aufzulösen [OFFEN] (`OLLAMA_FREIGABEPLAN.md`). Schwellen sind Startwerte und mit der ersten Messung zu kalibrieren.

### 2.4 Akzeptanzkriterien MVP

1. `adc-core verify` erkennt eine manipulierte Audit-Zeile (Test grün).
2. Schema-Tests: gültige und ungültige Rollen-/Policy-Beispiele werden korrekt akzeptiert/abgelehnt.
3. Ein Linear-Issue durchläuft `Awaiting HITL -> Approved` nur mit gültiger Hakan-Signatur; Selbstfreigabe durch Agent scheitert.
4. Zwei Agenten laufen read-only gegen lokales Ollama, Netzwerkprotokoll zeigt keine externen Modell-Aufrufe.
5. Datenklasse `Confidential` wird nie an Tier 1/2 geroutet (Test).
6. Keine Schreib-Tools aktiv, kein Außenwirkungs-Pfad vorhanden.
7. Benchmark-Gate-Messung dokumentiert.

### 2.5 Risiken

| Risiko | Wirkung | Gegenmaßnahme | Eintritt [ANNAHME] |
|---|---|---|---|
| Aufwand unterschätzt (Rust-Kern, Signatur, Linear-Bridge) | MVP rutscht | Puffer, Scope-Kürzung (§2.1), Python-Prototyp mit Migrationspfad für WP4-Bridge erlaubt | hoch |
| Paperclip-Advisory-Historie, `local_trusted`, Host-Prozess ohne Isolation | Sicherheitsvorfall | MVP nur in VM, Wegwerf-Werte, read-only, `authenticated`-Modus, Telemetrie aus | mittel |
| Plattform-Updates brechen Adapter/Plugin-API (hohe Änderungsrate) | Mehraufwand | Version pinnen, Contract-Tests (ADR-0001 §3.3) | mittel |
| Ollama-Install/GPU-Zugriff scheitert oder VM hat keine GPU | Benchmark nicht messbar | Ollama auf Host, VM spricht per Netz (nur Host-only Interface); Messung auf Host | mittel |
| Qwen-Qualität/Tool-Calling zu schwach | Agenten unbrauchbar | Fallback `qwen3:8b`; Rolle-spezifische Eskalation auf Tier 1/2 nur `Public` | mittel |
| Linear-Limits, Label-Gruppen-Verhalten unverifiziert (`research/04` [OFFEN]) | Workflow-Umbau | Vorab-Test im Sandbox-Workspace (halber Tag in WP4) | mittel |
| Krypto-Eigenbau/Fehlbenutzung | falsche Sicherheit | nur geprüfte Crates, kein Eigenentwurf, Review durch Hakan, `SECURITY/` Krypto-Notiz | niedrig-mittel |
| Zwei Wahrheiten (Plattform vs. ADC-State) | Inkonsistenz | Core maßgeblich für Rollen/Policy/Audit/HITL; Abweichung = Audit-Ereignis | mittel |
| Einfachheits-Gate (max. 3 Dienste) | Scope Creep | Paperclip, `adc-core`, Ollama; jeder vierte Dienst nur per ADR | niedrig |

## 3. Zustandsmaschine pro Arbeitspaket

Jedes Arbeitspaket (und jedes Linear-Issue) durchläuft diese Zustände. Linear bildet sie als Status ab (`research/04` §4.2), maßgeblich ist der ADC-Core.

```
Backlog -> Ready -> In Progress (Agent/Sandbox) -> In Review -> QA & Security Gate
   -> Awaiting HITL -> Approved -> Merged/Released (Canary -> Prod) -> Betrieb -> Telemetrie -> Done
Seitenzustände: Blocked (von jedem aktiven Zustand), Canceled, Rollback (nach Released/Betrieb)
```

| Zustand | Eintritt (Guard) | Ausführender | Austritt / Nachweis |
|---|---|---|---|
| Backlog | Issue mit `role:`, `type:`, `hitl:`-Label (Gateway lehnt sonst ab) | Mensch/Agent | Priorisierung |
| Ready | Akzeptanzkriterien, Risiko-Einstufung, Datenklasse gesetzt | PM-Rolle/Hakan | Zuweisung |
| In Progress | Budget frei, Agent aktiv, Sandbox-Run (ab Q1/2027, im MVP nur read-only) | Agent | Ergebnis + Diff-Hash im Audit |
| In Review | Reviewer (`reviewer:*`) gesetzt, Reviewer != Autor | Review-Rolle | Review-Kommentar |
| QA & Security Gate | Tests, Lint, Secret-/Dependency-Scan grün, Rollback-Test | QM-/Security-Rolle | Gate-Bericht im Audit |
| Awaiting HITL | `hitl:required`, Inbox-Eintrag mit Risiko, Kosten, Diff, Rollback-Plan | `adc-core` | Entscheidung Hakan |
| Approved | gültige Signatur Hakan, an Diff-Hash gebunden; nur Gateway setzt Status | Hakan | signiertes Token im Audit; Ablehnung -> Ready/Canceled |
| Merged/Released | Canary zuerst, dann Prod; Aktion nur mit Token (Broker) | Agent über Broker | Canary-Check grün, sonst Rollback |
| Betrieb | Monitoring aktiv, Kill-Switch erprobt | Ops-Rolle | Zeitraum ohne Vorfall (Dauer pro WP festlegen) |
| Telemetrie | Kosten, Latenz, Fehler, Qualität ausgewertet, Erkenntnisse in `docs/` | Dashboard/QM | Lessons Learned, Folge-Issues |
| Done | Telemetrie bewertet, Audit-Kette verifiziert | Gateway | Abschluss im Audit |
| Blocked | Abhängigkeit/Freigabe fehlt | beliebig | Rückkehr in vorherigen Zustand |
| Rollback | Fehlschlag in Canary/Betrieb | Gateway + Hakan | Wiederherstellung belegt, Issue zurück nach In Review |

[EMPFEHLUNG] Jeder Zustandswechsel erzeugt einen signierten Audit-Eintrag; kritische Wechsel (Approved, Released, Löschung, Budget, externe Kommunikation) nur mit Hakans Freigabe. [ANNAHME] Im MVP enden Pakete faktisch bei `Awaiting HITL`/`Approved` (keine Releases, keine Außenwirkung); Released/Betrieb/Telemetrie sind ab Q1/2027 aktiv.

## 4. Abhängigkeiten außerhalb des Teams

- Hakan: Freigabe Ollama-Install und Modell-Downloads, VM-Spike-Aktionen, Linear-Sandbox-Workspace (EU) und Wegwerf-Token, Signaturschlüssel-Ablage.
- Extern: Linear-API/Plan-Limits, Paperclip-Release-Tag, Crate-Verfügbarkeit (Ed25519/ML-DSA), Ollama-Modelllizenzen. [VERALTET-RISIKO] bei allen Versionen und Limits.

## 5. [OFFEN]

- Spikes 1-3 und 5-7 aus ADR-0001 nicht bestanden/ausgeführt.
- Benchmark-Schwellen sind unkalibriert; Ollama-GPU-Nutzung unbestätigt.
- Aufwandszahlen (PT) und Kalenderfenster ab Q2/2027 ohne Messbasis.
- Nextcloud/Obsidian-Entscheid für Kalender und Second-Brain.
