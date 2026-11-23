# ADR-0001: Adopt / Fork / Build der Control Plane

- Status: `accepted` (Hakan, 2026-11-23). Grundlage: Spike-Gate (§7) in Iteration 1-4 nachgewiesen (Isolation, Broker-Prototyp, Egress, Rollback; `docs/iteration-*/ABNAHMEPROTOKOLL.md`). Bekannte Verfehlung akzeptiert: AK-O (Sicherheits-Gate auf Holdout 12/13 verfehlt), MFA-Kompensation siehe ADR-0026. Restpunkte in §8 bleiben als Risiken stehen.
- Verantwortlicher (Entscheider): Hakan (alleiniger HITL-Entscheider)
- Datum: 2026-11-20
- Review-Datum: 2026-12-18 (Ende Spike/Iteration 1) und danach alle 3 Monate [ANNAHME]
- Begleitanalyse mit Quellen, Zahlen, Vergleichstabelle: `/home/hb/Dokumente/ADC/docs/iteration-0/research/00_ADOPT_FORK_BUILD_ANALYSE.md`
- Zahlen zu Sternen/Commits/Issues/Releases/Versionen: [VERALTET-RISIKO]

## 1. Kontext

[FAKT] ADC soll Org/Rollen, Scheduler, Approval/HITL, Audit, Kostenlimits, Agent-Isolation, Dashboard und Memory bereitstellen. Leitprinzip: Vorbilder (Trinity, Paperclip) nutzen statt neu erfinden; Eigenbau braucht ADR-Begründung (Master-Prompt Abschnitt 0). ADCs eigener Mehrwert: Datenklassen + Local-First-Routing, PQC-Signaturen, Linear-HITL, DSGVO-Konzept.

Randbedingungen [FAKT, Auftrag/Master-Prompt]:
- Betrieb nur in der QEMU-VM, Host unberührt.
- MVP: höchstens 3 neue Dienste.
- Rust nur für Sicherheitskerne.
- Hakan ist alleiniger HITL-Entscheider.
- Hardware: i9-11900F, 31 GB RAM, RTX 3080 10 GB; Ollama später auf dem Host.

Befunde (Kurz; Belege in der Analyse):
- [FAKT] Beide Plattformen sind lauffähig in der VM getestet. Trinity v1.0.5: Apache-2.0, Open-Core (Enterprise privat/kommerziell), 8 Plattform-Container, Docker-Socket im Backend, Agent-Egress offen, `sudo` im Agent, Audit nur Hash-Kette (opt-in). Paperclip: MIT, 1 Serverprozess + Postgres, Agent-Default ohne Containment, Audit manipulierbar, 12 Advisories (5 kritisch) in 8 Monaten, DNS-Rebinding-Advisory nicht abschließend widerlegt.
- [FAKT] Beide: keine Datenklassen, kein PQC, keine Linear-Anbindung, kein First-Class-Ollama, kein Kosten-/Risikoscore im Approval, keine Signatur-Freigabe.
- [FAKT] Beide: sehr hohe Änderungsrate (Trinity ca. 1.700 Commits in 11 Monaten, Top-Contributor 55 %; Paperclip Releases alle 2-3 Wochen, 498 Migrationen).

## 2. Optionen

| | A Trinity Basis | B Paperclip Basis | C Eigenbau schlank (beide nur Muster) | D Hybrid: Plattform + ADC-Schicht |
|---|---|---|---|---|
| Kern | Trinity + Erweiterungen im Kern | Paperclip + Erweiterungen im Kern | Rust/Python/TS selbst | Plattform bleibt unverändert, ADC-Core (Rust) setzt Policy durch (D1 Trinity, D2 Paperclip) |
| Dienste im MVP | 8 + Core + Ollama = 10 (Gate verletzt) | 3-4 | 2-3 | D1: 10 (verletzt); D2: 3 |
| Sicherheit | mittel (Socket, Egress, sudo) | niedrig-mittel (keine Isolation, Advisories) | hoch bei kleiner Fläche, aber ungeprüfter Eigencode | hoch: Durchsetzung außerhalb der Plattform |
| DSGVO | Default-Telemetrie an (abschaltbar) | Opt-out-Telemetrie | volle Kontrolle | wie Plattform, zusätzlich Egress-Filter |
| Wartung | Hersteller-Bus-Faktor, Enterprise-Schema-Kopplung | Hohe Änderungsrate, große Community | nur eigener Code, aber alles | dünne Schicht, Contract-Tests |
| Lock-in | Open-Core-Sog | gering (MIT) | keiner | gering (Plattform ersetzbar) |
| Time-to-Value | mittel | schnell | langsam | schnell (D2) |

Bewertungsdetails (1-5-Skala je Kriterium) stehen in Analyse §6.

## 3. Entscheidung (Empfehlung an Hakan)

[EMPFEHLUNG] **Option D2: Hybrid mit Paperclip als austauschbarer Verwaltungsplattform (Org, Scheduler, Run-Verwaltung, Dashboard) plus `adc-core` (Rust) als Policy-/Audit-/HITL-/Sandbox-Durchsetzungsschicht. Dünne Schicht, kein harter Fork.**

Prinzip: **Durchsetzung außerhalb der Plattform.** Die Plattform gilt als nicht vertrauenswürdig für Sicherheitsentscheidungen. Jeder Seiteneffekt (Tool-Aufruf, externe Kommunikation, Kosten, Modellaufruf, Schreibzugriff) läuft über `adc-core` (Tool-Broker/MCP-Gateway, Model-Router, Sandbox-Launcher). Ohne gültiges, von Hakan signiertes Freigabe-Token bei freigabepflichtigen Aktionen kein Durchgang.

Begründung der Wahl von Paperclip statt Trinity [ANNAHME: Gewichtung Sicherheit + Einfachheits-Gate am höchsten]:
1. Einfachheits-Gate: Paperclip = ein Prozess; Trinity = 8 Container (Analyse §3, §9). Ein Trinity-Betrieb im Rahmen des Gates ist nur durch Kern-Eingriffe möglich, was dem Ziel "dünne Schicht" widerspricht.
2. Erweiterbarkeit ohne Fork: Paperclip hat Plugin-SDK und externe Adapter (`packages/plugins/sdk`, `docs/adapters/external-adapters.md`).
3. Die größten Paperclip-Schwächen (Isolation, Audit-Manipulierbarkeit) sind genau ADCs Eigenbauteile; sie müssen auch bei Trinity ergänzt werden (offener Egress, sudo, keine Signatur).
4. MIT ohne Open-Core-Grenze, TS/React-Dashboard passt zur ADC-Sprachlinie.
5. Trinity bleibt als Muster (Skill-Gate-Hook, Hash-Kette, cap_drop-Härtung, Kill-Switch) und als dokumentierter Fallback (siehe §6).

Gegenargument, ehrlich: Trinity ist sicherheitsseitig reifer (Container-Isolation, Hash-Kette, 0 öffentliche Advisories; letzteres begrenzt aussagekräftig, da Fixes teils privat laufen). Paperclip hat die schlechtere Advisory-Historie. D2 ist deshalb **nur dann vertretbar**, wenn die Spikes in §7 bestehen.

**Status bleibt `proposed`, bis die Spikes (§7) positiv sind und Hakan zustimmt.**

### 3.1 Komponentenmatrix (Basis D2)

| Komponente | Adopt / Extend / Build | Begründung |
|---|---|---|
| Org/Rollen | **Extend** | Paperclip `companies`/`reportsTo`/Agent-CRUD adoptieren; Rollen sind dort nur Freitext+jsonb. ADC-Rollenschema (Pflichtfelder aus Master-Prompt Abschnitt 2) liegt als YAML in Git (Quelle der Wahrheit) und wird nach Paperclip gespiegelt. |
| Scheduler | **Adopt** | Heartbeat/Routines/Wakeup funktionieren (getestet). Läufe starten nur über ADC-Sandbox-Launcher. |
| Approval/HITL | **Extend + Build** | Paperclip-Approvals für interne Plattformereignisse (Hire-Gate verifiziert). ADC-HITL (Linear-Inbox, Risiko-/Kostenscore, Rollback-Plan, signiertes Token, Selbstfreigabe verboten) wird gebaut. Plattform-Approval allein genügt nie. |
| Audit | **Build (Rust)** | `activity_log` ist per SQL änderbar, ohne Hash/Signatur. `adc-core` führt eigenes append-only Audit (Hash-Kette + Hybrid-Signatur, Crates nach Prüfung, keine Eigenkrypto), Plattform-Events werden nur importiert. Trinity-Hash-Kette als Muster. |
| Kostenlimits | **Adopt + Extend** | Paperclip-Budgets als erste Bremse; `adc-core` setzt unabhängige, härtere Obergrenze im Router (Integer-Mikro-EUR, Muster FAC I8). Die ADC-Grenze ist maßgeblich. |
| Agent-Isolation | **Build** | Weder Paperclip (Host-Prozess) noch Trinity (Socket, Egress, sudo) reicht. Rootless Podman/MicroVM-Launcher, Egress-Allowlist nach Datenklasse, keine Host-Credentials, kein sudo. Muster: Trinity `cap_drop`/tmpfs/Hooks. |
| Dashboard | **Adopt + Extend** | Paperclip-UI für Agenten/Runs/Budgets; ADC-Module (HITL-Inbox, Security-Cockpit, Audit-Verify) als Plugin-UI. Kein Voll-Eigenbau in Iteration 1. |
| Memory | **Build (schlank)** | Keine Plattform liefert Obsidian/Nextcloud/pgvector. Iteration 1: Markdown+Git, Quellenpflicht, Quarantäne (FAC I5). pgvector per späterem ADR. |

### 3.2 Dienste im MVP (Einfachheits-Gate)

[ANNAHME Zählweise: dauerhaft laufender, neu zu betreibender Prozess]
1. Paperclip (inkl. embedded Postgres)
2. `adc-core` (Rust: Policy, Audit, Token-Prüfung, Tool-Broker, Router, Linear-Bridge als Modul)
3. Ollama (Host)

Sandbox (rootless Podman) ist Werkzeug, Linear ist externer SaaS. Eine vierte Komponente braucht einen eigenen ADR.

### 3.3 Fork- und Upgrade-Strategie: dünne Schicht

- Integrationsreihenfolge: öffentliche API/Plugin-SDK -> externer Adapter -> `process`/`http`-Adapter -> Konfiguration -> Patch-Queue (letzte Wahl).
- Kein Schreibzugriff auf Plattform-DB, kein ADC-Code im Plattform-Kern, Lesezugriff nur über API.
- Pinning: Release-Tag + Commit-Hash, Lockfile/Digest, keine Auto-Updates.
- Patch-Budget: max. 5 Patches, je Upstream-Issue/PR-Versuch.
- Upgrade monatlich oder <= 7 Tage nach kritischem Advisory: VM-Snapshot -> ADC-Contract-Tests (Adapter/Plugin-API, Approval-Flow, Budget-Pause, Health, Telemetrie aus) -> Canary-VM -> Freigabe Hakan -> Produktion.
- Harter Fork nur bei Auslöser aus §5 und mit Hakans Zustimmung.

## 4. Konsequenzen

Positiv:
- Sicherheitsrelevante Entscheidungen bleiben in ADC-Hand und überleben einen Plattformwechsel.
- 3-Dienste-Gate eingehalten; kleine Rust-Fläche (nur Sicherheitskern).
- Kein Pflegeaufwand für einen Fork-Zweig.

Negativ / Kosten:
- Zwei Wahrheiten (Plattform-State vs. ADC-State). Regel: ADC-Core ist maßgeblich für Rollen (YAML), Policy, Audit, HITL, Kostenobergrenzen; Plattform ist maßgeblich für Run-Zustand, Tickets/Heartbeats, UI. Abgleich per Sync, Abweichung = Audit-Ereignis.
- Integrationsaufwand (Adapter, Tool-Broker, Sandbox-Launcher) ist der größte Eigenbaublock.
- Abhängigkeit von Paperclip-Plugin-/Adapter-API, die sich ändern kann (Contract-Tests mindern, beseitigen nicht).
- Paperclip-Ticketsystem dupliziert Linear: nur interner Run-Kontext, Linear bleibt Board für HITL und Projekte.

Betriebsregeln (verbindlich bei Annahme):
- VM ohne Host-Bridging, ohne geteilten Browser, ohne Host-Logins (`~/.codex`, `~/.claude`), Telemetrie per Env abgeschaltet, Egress der VM gefiltert, Paperclip nie in `local_trusted` netzwerkexponiert.
- Agenten laufen nie direkt als Server-User; kein `dangerouslySkipPermissions` außerhalb der ADC-Sandbox.
- Modelle: Klasse >= `Confidential` nur lokal (Ollama). Gehostete CLI-Agenten (Claude Code, Codex, Gemini) nur für `Public`/`Internal` nach Policy.
- Keine Enterprise-Funktionen von Trinity eingeplant; Hakan ist einziger Mensch, Mehrbenutzer-RBAC/SSO entfällt.

## 5. Exit-, Rollback- und Fork-Kriterien

Rollback (technisch, jederzeit): VM-Snapshot (qcow2) + Plattform-DB-Dump + gepinnter vorheriger Tag; ADC-Core-Audit/YAML liegen außerhalb der Plattform und bleiben unberührt. Rollback-Test vor jedem Upgrade (Pflicht, Wiederherstellung belegen).

Exit-Auslöser (Plattform ersetzen: Wechsel zu Trinity-Variante oder Option C), eines genügt, Entscheidung durch Hakan:
1. Spike-Gate (§7) schlägt fehl und lässt sich nicht mit Adapter/Konfiguration beheben.
2. Kritisches Advisory ohne Upstream-Fix innerhalb von 14 Tagen oder zwei kritische Advisories innerhalb von 90 Tagen, die Isolation/AuthZ betreffen.
3. Ein Agent verlässt in einem ADC-Sandbox-Test die Sandbox oder umgeht den Tool-Broker.
4. Zwei aufeinanderfolgende Upgrades, die jeweils > 3 Personentage Anpassung erzwingen, oder Plugin-/Adapter-API bricht ohne Migrationspfad.
5. Lizenzwechsel (nicht mehr MIT/Apache), neue Open-Core-Sperre für benötigte Funktionen, oder Telemetrie/Outbound nicht abschaltbar.
6. Kein Release über 90 Tage oder Projekt archiviert.
7. Dienste-Gate (>3) nur dauerhaft erfüllbar durch Plattformwechsel.

Harter-Fork-Auslöser (nur mit Hakans Freigabe): Patch-Budget (5) überschritten und Patches sind für ADC-Sicherheit unverzichtbar; Upstream lehnt sie ab; und Aufwand für Fork-Pflege ist nach Schätzung < Aufwand für Plattformwechsel. Fork heißt: umbenennen (Marken §6 Apache bzw. [OFFEN] Paperclip), Pflege nur Security-Backports, keine Feature-Merges.

Exit-Aufwand-Eindämmung: ADC hält Rollen (YAML), Policy, Audit, HITL, Budgets, Memory (Markdown/Git) selbst; aus der Plattform exportiert werden nur Run-Historie und Tickets (API-Export als JSON, Test im Spike).

Fallback-Pfade bei Exit:
- Trinity (D1) nur mit begründeter Gate-Ausnahme (separater ADR, 8 Container) oder reduziertem Compose.
- Option C: `adc-core` + eigener schlanker Scheduler; Muster aus beiden Plattformen.

## 6. Verworfene Optionen

- **A/D1 Trinity**: verworfen als Standard, nicht als Fallback. Gründe: 8 Container (Gate), Socket-Pflicht, Open-Core-Verzahnung (`enterprise_*`-Tabellen im OSS-Schema), Hersteller-Bus-Faktor (Top-Contributor 55 %), Python/Vue statt TS/React, Default-Telemetrie an. Stärken (Isolation-Gerüst, Hash-Kette) werden als Muster übernommen.
- **B Paperclip hart geforkt**: verworfen. Fork-Drift bei Releases alle 2-3 Wochen und 498 Migrationen ist für einen Einzelentscheider nicht tragbar.
- **C Eigenbau schlank**: verworfen als Startoption, bleibt Rückfall. Gründe: größter Aufwand, Leitprinzip "Vorbilder statt Neuerfindung", FAC-Historie (Sandbox-MVP mit 7/14 simulierten Punkten). Eigenbau begrenzt auf das, was keine Plattform liefert (Sicherheits-/Policy-Kern).

## 7. Bedingungen vor Status `accepted` (Spike-Gate, kleinster Aufwand zuerst)

[EMPFEHLUNG] Alle in der VM, mit Wegwerf-Werten, nur nach Hakans Freigabe der Aktionen; keine Exploit-Entwicklung, nur Verhaltensprüfung der eigenen Integration.
1. **Isolation-Spike**: Paperclip-Agent läuft über ADC-Launcher (rootless Podman, Egress-Allowlist); Nachweis: kein Zugriff auf Host-Home/Docker-Socket/Credentials, kein sudo, Netzzugriff nur zur Allowlist. [OFFEN]
2. **Broker-Spike**: Seiteneffekt-Tool nur über `adc-core`, ohne Token blockiert, mit Hakans Token durchgelassen, Aufruf im signierten Audit. [OFFEN]
3. **Paperclip-Rest-Tests (aus Q4 §11)**: `authenticated`-Modus, Cross-Tenant mit zweiter Company, Skill-Import-Verhalten, DNS-Rebinding mit echtem Rebinding-Aufbau (Q4: nicht erledigt); Ergebnis bestimmt, ob `local_trusted` überhaupt eingesetzt wird (Empfehlung: `authenticated`). [OFFEN]
4. **Ollama-Spike**: ein Agent über `opencode`/`http`/`process`-Adapter gegen lokalen Ollama (Modell < 10 GB VRAM, Wahl im Modelldokument) ohne externen Aufruf. [OFFEN]
5. **Export/Rollback-Test**: Tickets/Runs als JSON exportiert, Snapshot-Rollback erfolgreich. [OFFEN]
6. **Telemetrie/Egress**: Paperclip-Telemetrie aus, VM-Egress protokolliert, keine unerwarteten Ziele. [OFFEN]
7. **Lizenz-Rest**: Teil-Lizenzen (`skills/*/LICENSE`, `packages/adapters/hermes/LICENSE`, `ui/public/brands/adapters/LICENSE`, `packages/shared/src/cliplab/LICENSE`) lesen; nur MIT/kompatible Pakete einsetzen. [OFFEN]

Bestehen 1-3 nicht: Exit-Kriterium 1 greift, Hakan entscheidet zwischen D1 (mit Gate-Ausnahme) und C.

## 8. Offene Punkte

- [OFFEN] Trinity-Enterprise-Preise/Vertragsbedingungen (nicht benötigt, nur falls Fallback D1 relevant wird).
- [OFFEN] Namens-/Markenrechte beider Projekte für einen Fork.
- [OFFEN] Telemetrie-Default Paperclip; Telemetrie-Payload Trinity.
- [OFFEN] Gesamtzahl/Struktur der Paperclip-Contributors (nur erste API-Seite), Gesamt-Commitzahl.
- [OFFEN] Durchsetzung von Trinity-Gate/Kosten/Kill-Switch und Paperclip-Budgets unter echter Last (ohne Modell-Key nicht testbar).
- [OFFEN] Fähigkeiten Better Auth (MFA/Passkeys) in Paperclip.
- [ANNAHME] VM-Bemessung 8 GB RAM / 4 vCPU für Plattform + 2 Agenten; Last nicht gemessen.
- [ANNAHME] Review-Datum 2026-12-18.

## 9. HITL-Entscheidungspunkte für Hakan

1. Option D2 (Paperclip + ADC-Core, dünne Schicht) als Arbeitsrichtung freigeben, zunächst nur für den Spike (§7).
2. Zählweise "Dienst" bestätigen (Ollama zählt, Linear nicht, Sandbox nicht).
3. Freigabe der Spike-Aktionen in der VM (Podman-Install in der VM, Wegwerf-Keys, keine Host-Änderung).
4. Nach Spike: `accepted` oder Wechsel zu D1/C.

## 10. Quellen (Abrufdatum 2026-11-20)

- https://github.com/Abilityai/trinity (README Open-Core-Tabelle, `LICENSE`, `NOTICE`, `docs/ENTERPRISE.md`), https://api.github.com/repos/Abilityai/trinity
- https://github.com/paperclipai/paperclip (`LICENSE`, `packages/plugins/sdk/README.md`, `docs/adapters/external-adapters.md`), https://api.github.com/repos/paperclipai/paperclip (Contributors, Releases, Security-Advisories)
- Lokale Tests/Analysen: `docs/iteration-0/references/{TRINITY_FIRST_LOOK,TRINITY_TEST,PAPERCLIP_FIRST_LOOK,PAPERCLIP_TEST}.md`, `docs/iteration-0/inputs/FAC_ideas.md`, `docs/iteration-0/hardware_inventory.md`
- Vollständige Quellenliste und Zahlenherkunft: Begleitanalyse §0
