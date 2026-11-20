# 06 – Sicherheits-/Krypto-/Berechtigungsmatrix (Stufe 0b, Punkt 6)

Stand: 2026-11-20. Rein defensive Planung (Architektur und Kontrollen); keine Angriffstests, keine Installation, keine Accounts. Alle Versionen/Sterne/Preise [VERALTET-RISIKO].
Eingaben: `references/TRINITY_TEST.md`, `references/PAPERCLIP_TEST.md`, `references/TRINITY_FIRST_LOOK.md`, `hardware_inventory.md`, Master-Prompt Abschnitte 0-2, 4, 5/0b.6.

## 0. Kernaussagen

- [EMPFEHLUNG] Sicherheitskern = Policy Decision Point (PDP, deny-by-default) + Audit-Log (Hash-Kette, signiert, extern verankert) + Sandbox je Agent. Diese drei sind **ADC-eigener Mehrwert**, weil weder Trinity-OSS noch Paperclip sie liefern (Befunde §1).
- [EMPFEHLUNG] Einfachheits-Gate: MVP braucht **keinen** Keycloak/OpenBao-Dienst. MVP-Secrets: SOPS+age (Dateiformat, kein Dienst); MVP-Auth: einzelner Owner (Hakan) mit Passkey via Reverse-Proxy/Plattform-Login. OpenBao und Keycloak sind Phase 2 (ADR-S3/S4), sobald >1 Mensch oder dynamische Secrets nötig sind.
- [EMPFEHLUNG] PQC nur dort, wo es Mehrwert ohne Eigenbau gibt: Audit-Signaturen (Ed25519 + ML-DSA dual, SLH-DSA für Langzeit-Anker), Backup-/Inter-Node-KEM hybrid (X25519+ML-KEM), Artefakt-Signing dual. Kein einziges der ML-DSA/ML-KEM-RustCrypto-Crates ist unabhängig auditiert (§7) -> Hybrid-Pflicht + Crypto-Agility-Trait.
- [OFFEN] FIPS 206 (FN-DSA) ist nach verfügbaren Quellen noch nicht als öffentlicher Draft/Final bestätigt (§7.3). Nicht in kritischen Pfad aufnehmen.
- [OFFEN] OWASP-LLM-Top-10 „2026“ wurde nur über Sekundärquellen (CSA-Blog) aufgelöst, die OWASP-Seite zeigte 2025 (§10).

## 1. Befunde aus den Vorbild-Tests (Eingangsdaten) und abgeleitete Kontrollen

| # | Befund | Quelle | Risiko für ADC | Kontrolle in diesem Dokument |
|---|---|---|---|---|
| F1 | Trinity-Backend und Vector mounten `/var/run/docker.sock` (`:ro` schränkt API nicht ein) = Host-Root-äquivalent | [FAKT] TRINITY_TEST.md §7 | Backend-Kompromittierung -> Host | §4.2: Rootless Podman, **kein** Socket im Control-Plane-Container; Container-Start nur über schmalen ADC-Spawner (Socket-Proxy mit Allowlist) |
| F2 | Trinity-Agent: `sudo -n` ohne Passwort, `NoNewPrivs: 0`, Full-Cap-Set | [FAKT] TRINITY_TEST.md §7 | Root im Container, Cap-Missbrauch | §4.3: `sudo` entfernen, `no-new-privileges`, `cap_drop=ALL`, User-NS |
| F3 | Trinity-Agent-Egress offen (`example.com` -> 200; Backend im selben Netz erreichbar) | [FAKT] TRINITY_TEST.md §7 | Exfiltration, Injection-Callback | §4.4: Egress-Allowlist je Datenklasse/Tier, Proxy, internes Netz getrennt |
| F4 | Trinity-Defaults senden an `intake.abilityai.dev`/GitHub (Telemetrie, Intake, Bug-Reporting, Template-Registry) | [FAKT] TRINITY_TEST.md §1 | Datenabfluss by default | §4.4/§12: Telemetrie-Flags als Pflicht-Hardening, CI-Check |
| F5 | Trinity-Audit-Hash-Kette opt-in, rein lokal, ohne Signatur | [FAKT] TRINITY_TEST.md §6 | DB-Admin kann umschreiben | §6: ADC-Audit-Service, signiert + extern verankert |
| F6 | Paperclip `activity_log`: UPDATE/DELETE als DB-Owner (Superuser) technisch möglich; Löschpfade im Code | [FAKT] PAPERCLIP_TEST.md §6 | Nicht manipulationsgeschützt | §6: append-only per DB-Rolle (INSERT-only), Trigger, Hash-Kette, Signatur |
| F7 | Paperclip `process`-Adapter läuft als VM-User, sudo + Docker-Gruppe, kein Containment; `dangerouslySkipPermissions` Default `true` im `claude-local`-Pfad (nicht getestet) | [FAKT] PAPERCLIP_TEST.md §5; [OFFEN] Verhalten | Agent = User-Rechte | §4: Adapter nur mit Sandbox-Provider; Default verboten |
| F8 | Paperclip-Advisories u. a. unauth. RCE/DNS-Rebinding/Skill-Exfiltration; `authenticated`-Modus, Skill-Import, Cross-Tenant nicht getestet | [FAKT] PAPERCLIP_TEST.md §7 | Plattformrisiko | §5/§9: Loopback-only, Host-Header-Guard, Skills nur signiert/gepinnt; [OFFEN] Folgetest |
| F9 | Trinity: SSO/OIDC, 2FA, Advanced RBAC, Credential-Vault, SIEM-Export sind Enterprise (kommerziell, Preise nicht öffentlich) | [FAKT] TRINITY_FIRST_LOOK.md §6 | Lizenz-/Lock-in-Risiko | §8: Keycloak/OpenBao statt Enterprise |
| F10 | Trinity-Skill-Gate ist Skill-Ladegate, ohne Rollenbesetzung unerreichbar (`approver_unassigned`); Durchsetzung nicht getestet | [FAKT]/[OFFEN] TRINITY_TEST.md §6 | HITL-Lücke | §3.3: HITL-Gate im ADC-PDP, nicht allein in der Plattform |
| F11 | Trinity-Frontend läuft als Vite-Dev-Server (997 MiB), Standard-Compose bindet auf alle Interfaces | [FAKT] TRINITY_TEST.md §1/§2 | Angriffsfläche | §4.5: Loopback-Override, Prod-Build |
| F12 | Redis/Postgres teils ohne `cap_drop` | [FAKT] TRINITY_TEST.md §7 | Hardening-Lücke | §4.5 |

## 2. Datenklassen und Grundregeln

[FAKT] Klassen laut Master-Prompt: `Public`, `Internal`, `Confidential`, `Restricted`, `Secret`; ab `Confidential` verlässt nichts das lokale System ohne explizite Freigabe.

| Klasse | Beispiele | Tier-0 lokal (Ollama) | Tier-1 (OpenRouter, Low-Cost) | Tier-2 (Frontier) | Logging-Inhalt | Default-TTL (Vorschlag) |
|---|---|---|---|---|---|---|
| Public | veröffentlichte Posts, Doku | ja | ja | ja | voll | unbegrenzt |
| Internal | interne Notizen, ADR-Entwürfe, Roadmap | ja | **nein** (Standard) | nur mit Policy-Freigabe + Maskierung | voll | 3 Jahre/Review |
| Confidential | Kundendaten, Verträge, Finanzen, Personenbezug | ja | nein | **nein**, außer HITL-Freigabe je Vorgang (Hakan) | Hash+Metadaten, Inhalt verschlüsselt | 12-24 Monate / Zweckbindung |
| Restricted | Strategie, Rechtsfälle, Gesundheits-/Art.-9-Daten, Bilanz | ja, nur Sandbox ohne Egress | nein | nein | nur Metadaten, Inhalt envelope-verschlüsselt | zweckgebunden, kurz |
| Secret | API-Keys, Private Keys, Passwörter, Recovery-Codes | **nie im Kontext** (Secret-Broker injiziert nur ins Tool) | nein | nein | nie; nur Zugriffs-Event | bis Rotation |

- [EMPFEHLUNG] Klassifizierung = Label am Datenobjekt (Herkunft vererbt, **höchste Klasse gewinnt** beim Mischen/Zusammenfassen; Downgrade nur durch Hakan-HITL oder regelbasierte Deklassifizierung mit Audit).
- [EMPFEHLUNG] Router (PDP-Aufruf) prüft vor **jedem** Modellaufruf: `max(data_class im Kontext) <= tier_ceiling(model)`. Fail-closed: unbekannte Klasse = Restricted.
- [ANNAHME] Tier-0-Modelle müssen auf 10 GiB VRAM stabil laufen (siehe Modell-Matrix, separate Datei); hier nur Klassenzuordnung.

## 3. Berechtigungsmatrix

### 3.1 Modell: RBAC + ABAC (zwei Schichten)

- [EMPFEHLUNG] **RBAC** definiert Rolle -> Tool-Menge (statisch, YAML im Repo, Review per PR). **ABAC** ergänzt Laufzeit-Attribute: `data_class`, `model_tier`, `egress_zone`, `cost_so_far/budget_limit`, `risk_score`, `time_window`, `task_origin` (Mensch/Agent/Extern-Daten), `taint` (Kontext enthält untrusted Inhalt).
- [EMPFEHLUNG] Policy Engine (Rust, ADC-Kern): deny-by-default, Entscheidung = `allow | deny | require_hitl(level) | require_sandbox(profile)`; jede Entscheidung wird auditiert. Policy-Sprache für MVP: einfache deklarative Regeln (YAML) mit Rust-Evaluator; Cedar/OPA nur als Alternative im ADR-S1 prüfen ([OFFEN], nicht aufgelöst).
- [FAKT] Agenten-Pflichtfelder (Master-Prompt §2): `role_id, goal, allowed_tools, forbidden_actions, data_classification_clearance, escalation_rules, kpis, budget_limit, audit_log_stream, model_tier` -> direkte Eingabe für PDP.
- [EMPFEHLUNG] Prinzip: Agent-Identität ist eigenständig (eigener Principal, kurzlebiges Token), **nie** das Token des Menschen (Linear-MCP handelt laut Master-Prompt §4 als autorisierender User -> Attribution beachten; eigener Actor [OFFEN]).

### 3.2 HITL-Schwellen

| Stufe | Name | Auslöser (Beispiele) | Freigeber | Mechanik |
|---|---|---|---|---|
| H0 | Auto | read-only auf Public/Internal, Tier 0, innerhalb Budget | - | Audit |
| H1 | Notify | schreibend, intern, reversibel (Draft, Branch) | - (Post-hoc-Review) | Audit + Inbox-Eintrag |
| H2 | Approve | externe Wirkung (Post, Mail, Kommentar extern), neue Abhängigkeit, Budget > Limit, Tier-2 mit Internal | Hakan | signiertes HITL-Token (§7.4), Diff + Rollback-Plan |
| H3 | Approve + Cooling-off/2-Faktor | Zahlung, Löschung/Archivierung, Rechte-/Policy-Änderung, Deklassifizierung, Confidential an Tier 1/2, neue Agentenrolle, Massenänderung | Hakan, Passkey-Step-up, ggf. 2. Bestätigung nach Wartezeit | Token an Aktion+Hash der Parameter gebunden, einmalig, TTL kurz |
| H4 | Verboten für Agenten | Policy/Berechtigung mit Produktionswirkung selbst ändern (Master-Prompt §2), Secret-Klartext lesen, Audit-Schreibrechte ändern | nur Mensch außerhalb des Agentenpfads | technisch nicht erreichbar |

### 3.3 Matrix Datenklasse x Rolle x Tool x Tier x HITL

Legende: Tier T0/T1/T2; HITL H0-H3; „-“ = verboten (deny). Rollen aus dem 15er-Katalog (Auszug, die sicherheitsrelevanten 8); `Clr` = `data_classification_clearance`. Operationen: R = lesen, W = schreiben/ändern, X = ausführen/senden.

| Rolle (Clr) | Tool-Gruppe | Public | Internal | Confidential | Restricted | Secret |
|---|---|---|---|---|---|---|
| Board/Owner (Hakan, Restricted) | alle, über HITL-Inbox | R/W H0, Tier alle | R/W H0, T0-T2 | R H0 (T0), Tier-Wechsel H3 | R H1 nur T0 | nur via Broker, H3 |
| CEO-Agent (Internal) | Linear (R/W), Obsidian (R/W), Search | R/W H0, T0-T2 | R H0 / W H1, T0 (T2 nur H2) | - | - | - |
| Finanzen/Controlling (Confidential) | DB-R Kostendaten, Tabellen, Linear (R) | R H0 | R/W H1, T0 | R H1, T0 nur; W H2 | - | - |
| Vertrieb (Confidential) | CRM (R/W), Mail-Draft | R H0, T1 ok | R H0, W H1, T0 | R H1 (T0), **externer Versand X H2** | - | - |
| Marketing/Content (Internal) | Social-APIs, CMS | R/W H1, T1/T2 ok; **Veröffentlichung X H2** | R H0, T0; W H1 | - | - | - |
| Entwicklung (Internal) | Git (Branch W, **kein main**), Sandbox-Exec, Package-Registry | R/W H1 | R H0 / W H1 (T0) | - | - | - |
| QM/Testing/Security (Internal, Security: Confidential-Metadaten) | Scanner (read-only), Test-Sandbox | R/X H0 | R/X H0 | Metadaten-R H1 | - | - |
| Security-Ops-Agent (Confidential) | Audit-Log (R), Scan-Reports, Kill-Switch-Vorschlag | R | R | R H1 | - | Zugriffs-Events R |

- [EMPFEHLUNG] Vollständige Matrix für alle 15 Rollen x Tool-Gruppen wird in Iteration 1 als `SECURITY/policy/matrix.yaml` generiert und per Property-Test (Monotonie: höhere Klasse -> nie weniger Restriktion) validiert. Die Tabelle oben ist das Zielmuster, nicht die Endfassung.
- [EMPFEHLUNG] Tool-Gruppen-Defaults: `Exec/Shell` nur in Sandbox-Profil (§4), `Net-Egress` nur über Proxy (§4.4), `Mail/Social/Payments` immer mindestens H2, `Delete/Archive/Mass-Edit` mindestens H3, `Secrets` nur Broker.
- [EMPFEHLUNG] Taint-Regel (Prompt-Injection, §5): Kontext mit `taint=untrusted` darf **keine** Tools mit Außenwirkung auslösen (Stufe sinkt auf „require_hitl >= H2“), unabhängig von der Rolle.

## 4. Sandboxing und Isolation

### 4.1 Optionenvergleich

| Option | Isolation | Aufwand | GPU/Ollama | Kosten | Bewertung |
|---|---|---|---|---|---|
| Rootless Podman (User-NS, seccomp, cap_drop) | Kernel-geteilt, gut | gering | Ollama läuft auf Host, Agent ruft Loopback-/Socket-Endpoint | 0 | **Standard MVP** |
| Podman + gVisor (`runsc`) | User-Space-Kernel, stärker | mittel | Agenten brauchen keine GPU | 0 | Phase 2 für Exec-Sandboxes |
| MicroVM (Firecracker / Kata) | Hardware-Virtualisierung, stark | hoch | nicht nötig | 0 | Phase 2/3 für untrusted Code (`/dev/kvm` vorhanden, [FAKT] hardware_inventory.md) |
| QEMU-VM (aktuell) | stark, grob | vorhanden | - | 0 | Plattform-Hülle (Outer Box) bereits Ist-Zustand |
| Docker + Socket (Trinity-Default) | schwach (F1) | - | - | 0 | **ablehnen** |

- [FAKT] Resolved (GitHub-API, 2026-11-20): `containers/podman` v6.2.0, `kata-containers` 4.4.0, `firecracker` v1.18.0, `google/gvisor` release-20261116.0 [VERALTET-RISIKO]. Docs: https://docs.podman.io/en/latest/markdown/podman-run.1.html , https://firecracker-microvm.github.io/ , https://katacontainers.io/ , https://gvisor.dev/ (Abruf 2026-11-20, HTTP 200).
- [FAKT] Podman/Docker sind auf dem Host **nicht installiert** (hardware_inventory.md); Trinity/Paperclip-Tests liefen in der QEMU-VM mit Docker 26.1.5. [EMPFEHLUNG] Zielzustand: ADC-Plattform in der VM mit **rootless Podman**; Installation nur nach Freigabeplan.
- [OFFEN] Ob Trinity ohne Docker-API (Podman-Socket, Compat) lauffähig ist, wurde nicht getestet; das ist Teil der Adopt/Fork-ADR (Datei 00).

### 4.2 Control-Plane-Härtung (Antwort auf F1, F11, F12)

1. [EMPFEHLUNG] Kein Container-Runtime-Socket in Backend/Vector. Agent-Lifecycle über einen **Spawner** (kleiner Rust-Dienst ohne Netzwerk-Egress, Unix-Socket, Allowlist: nur `create/start/stop/rm` für Images mit gepinntem Digest und festen Sicherheitsprofilen). Alternativ Socket-Proxy mit API-Allowlist; Variante per ADR-S2.
2. [EMPFEHLUNG] Alle Plattform-Container: `cap_drop=ALL`, `no-new-privileges`, read-only Root-FS, `tmpfs` für `/tmp` (`noexec,nosuid`), Nicht-Root-User, Ressourcenlimits; redis/postgres ebenfalls (F12).
3. [EMPFEHLUNG] Ports nur `127.0.0.1` (Override wie im Trinity-Test); Zugriff von außen ausschließlich über TLS-Reverse-Proxy (§8.3). Prod-Build statt Vite-Dev-Server (F11).
4. [EMPFEHLUNG] Datenbankrollen getrennt: App-Rolle ohne Superuser (F6: Paperclip-Rolle war Superuser), Audit-Rolle INSERT-only.

### 4.3 Agent-Sandbox-Profile (Antwort auf F2, F7)

| Profil | Verwendung | Capabilities | Rechte | Netz | FS |
|---|---|---|---|---|---|
| `sb-readonly` | Recherche/Lesen intern | keine (`cap_drop=ALL`) | uid ≠ 0, kein `sudo` im Image, `no-new-privileges`, seccomp-Default | nur interner Proxy | Workspace ro, tmpfs |
| `sb-dev` | Code/Tests | keine | wie oben, `RLIMIT`, PIDs-Limit | Proxy mit Paket-Registry-Allowlist | Workspace rw (Git-Worktree), kein Host-Mount |
| `sb-untrusted` | fremder Code/Skills/Dateien | keine | gVisor oder MicroVM (Phase 2) | **kein Netz** | nur Eingabe ro, Ausgabe über Quarantäne-Volume |
| `sb-egress-review` | Tool mit Außenwirkung | keine | Aktion nur über Broker-Tool (nicht Shell) | nur Zielhost laut Policy | - |

- [EMPFEHLUNG] Image-Regeln: `sudo` entfernen, kein Paketmanager zur Laufzeit, Images per Digest pinnen, SBOM, Signatur-Check (§7.5). Das Trinity-Base-Image (2,14 GB, [FAKT] TRINITY_TEST.md) wird als Eigen-Image ohne `sudo` und ohne Gruppe `sudo` neu gebaut ([ANNAHME]: Base-Image-Template ist änderbar, nicht getestet).
- [EMPFEHLUNG] Secrets nie als Umgebungsvariablen im Agent-Container; stattdessen Broker-Aufruf (Tool bekommt Credential serverseitig, Agent sieht nur Ergebnis).
- [EMPFEHLUNG] Paperclip-Adapter: `process`/`claude-local` nur innerhalb Sandbox-Profil; `dangerouslySkipPermissions=false` fest ([OFFEN] Verhalten verifizieren, PAPERCLIP_TEST.md §5).

### 4.4 Netzwerk/Egress (Antwort auf F3, F4)

- [EMPFEHLUNG] Zonen: `z-control` (Control Plane, DB), `z-agent` (Agent-Container, kein Zugriff auf `z-control` außer Broker/MCP-Gateway), `z-egress` (ein Forward-Proxy mit Domain-Allowlist, TLS-Logging der Ziel-Hosts/SNI, kein Inhalt). Default-Route der Agent-Netze: **deny**.
- [EMPFEHLUNG] Allowlist pro Rolle/Datenklasse: Confidential/Restricted-Kontexte -> Egress komplett aus (nur lokales Ollama + interner MCP-Bus). Tier-0 -> Ollama-Endpoint auf Host nur über dedizierten Port/Socket.
- [EMPFEHLUNG] DNS-Egress kontrollieren (interner Resolver, nur Allowlist), um Exfiltration über DNS zu vermeiden.
- [EMPFEHLUNG] Trinity-Telemetrie/Intake/Bug-Reporting/Template-Registry: per `.env` aus (Flags siehe TRINITY_TEST.md §1); CI-Check, der „nicht abgeschaltet“ als Fehler wertet. Skills-Source `abilityai/trinity-skills @ v0.5.0` nur gepinnt/gespiegelt ([OFFEN] Abruf bei Syncs).

### 4.5 Audit der Sandbox selbst

- [EMPFEHLUNG] Jeder Container-Start/Stop, Policy-Profil, Image-Digest, Egress-Verbindungen (Ziel, Bytes) -> Audit-Strom `sandbox.*`.

## 5. Schutzkonzept gegen Prompt Injection (defensiv)

[FAKT] Prompt Injection steht in OWASP-LLM-Liste auf Platz 1 und ist Hauptpfad zu ASI01 (Agent Goal Hijack) (§10). Es gibt keine vollständige Prävention; Ziel ist **Schadensbegrenzung durch Architektur**, nicht „besserer Filter“.

| Schicht | Maßnahme | Ort |
|---|---|---|
| 1. Trennung | Instruktionen (Rolle/System/Policy) und Daten (Mails, Webseiten, Issues, Repos, PDFs) strikt getrennt; externe Inhalte als `untrusted-data` markiert (Delimiter + Metadaten), nie in Systemprompt | Prompt-Builder |
| 2. Taint-Tracking | Kontext mit untrusted Herkunft setzt `taint=true`; vererbt sich auf Ableitungen/Zusammenfassungen/Memory-Einträge | PDP, Memory-Bus |
| 3. Capability-Entzug bei Taint | Bei taint: nur Lese-Tools; Außenwirkung (Mail, Post, Git-Push, Zahlung, Löschen, neue Tools) erfordert H2/H3 unabhängig von Rolle | PDP |
| 4. Minimale Tools | `allowed_tools` pro Rolle klein; MCP-Server gepinnt, Tool-Beschreibungen gehasht (Tool-Poisoning-/Rug-Pull-Erkennung bei Änderung = Alarm) | MCP-Gateway |
| 5. „Lethal trifecta“ vermeiden | Nie gleichzeitig: Zugriff auf private Daten + untrusted Eingabe + Egress-Kanal im selben Agent-Kontext. Wenn zwei davon nötig -> dritte per Sandbox/Egress-Block abschneiden | Rollen-/Sandbox-Design |
| 6. Ausgabe-Validierung | Tool-Argumente gegen JSON-Schema/Allowlist; URLs/Pfade/Empfänger gegen Policy; Markdown-/HTML-Rendering ohne Auto-Fetch von Bildern/Links (Exfil-Kanal) | Tool-Wrapper, Dashboard |
| 7. Filter (nur Zusatz) | Pre-Filter/Klassifikator für Injection-Muster in Google/Gmail/Web-Ingest; Treffer -> Quarantäne + Markierung „verdächtig“ (Master-Prompt §0) | Ingest-Pipeline |
| 8. HITL-Bindung | Freigabe-Token an exakte Parameter gebunden; Agent kann Parameter nach Freigabe nicht ändern (Hash-Vergleich) | HITL-Service |
| 9. Memory-Hygiene | Schreiben in Second Brain/Memory nur mit Quelle + Taint-Label; Einträge mit taint werden nicht automatisch zu Instruktionen/Skills befördert; Skill-Änderungen nur per PR + Review | Memory-Bus, Repo |
| 10. Erkennung | Anomalie-Regeln: Tool-Aufruf-Muster, ungewöhnliche Ziel-Hosts, Prompt-Länge, Wiederholschleifen, Budget-Spitzen -> Kill-Switch-Vorschlag (§9) | Telemetrie |

- [EMPFEHLUNG] Monatlicher Red-Team-/Injection-Simulationsplan siehe §13 (nur Plan; Ausführung nur in Sandbox mit synthetischen Daten und nach Freigabe).
- [FAKT] Paperclip-Advisory „Malicious skills exfiltrate/destroy user data“ ist im Test **nicht** geprüft (PAPERCLIP_TEST.md §7) -> Skills als Lieferkettenrisiko behandeln (§7.5).

## 6. Audit-Log: append-only, signiert, verankert (Antwort auf F5, F6)

- [EMPFEHLUNG] Eigenständiger **ADC-Audit-Writer** (Rust) neben der Plattform-DB: Plattform-Events (Trinity `/api/audit-log`, Paperclip `activity_log`) werden **zusätzlich** gespiegelt; ADC-eigene Entscheidungen (PDP, HITL, Router, Spawner, Secret-Broker) direkt.
- Struktur je Eintrag: `seq, ts, principal, action, resource, policy_decision, data_class, request_hash, prev_hash, entry_hash`; Hash = SHA-256 (oder SHA-3-256) über kanonisches CBOR/JSON.
- Integrität: Hash-Kette + **Merkle-Checkpoint** je Intervall (z. B. stündlich), Checkpoint **dual signiert** (Ed25519 + ML-DSA-65, §7.2); optional wöchentlicher SLH-DSA-Anker als Langzeitnachweis. Format-Anlehnung: transparency-log-Konzept (https://www.rfc-editor.org/rfc/rfc9162 , Abruf 2026-11-20, HTTP 200).
- Externe Verankerung: Checkpoint-Hash wöchentlich auf separatem Medium (Offline-USB/anderer Host/Git-Tag in privatem Repo). [OFFEN] ob öffentliches Timestamping (RFC 3161-TSA) gewünscht -> Hakan.
- DB-Härtung: Audit-Rolle `INSERT`-only, kein `UPDATE/DELETE/TRUNCATE`; Schreibpfad über eigene DB-Rolle; Superuser nicht für App; Trigger blockiert Änderungen; separate Instanz oder Schema mit anderem Owner. [FAKT] Paperclip-Rolle war Superuser (F6) -> in Fork nicht übernehmen.
- Signaturschlüssel: nie im selben Prozess wie die Agenten; Signer im eigenen Container/Hardware-Token ([OFFEN] Hardware-Token-Wahl, z. B. FIDO2/YubiKey für Hakans HITL, kein PQC-Token-Support angenommen).
- Aufbewahrung: Audit ist **kein** „Löschen auf Zuruf“ -> personenbezogene Felder pseudonymisieren/verschlüsseln (Crypto-Shredding: Schlüssel je Betroffenem/Zeitraum löschen) statt Zeilen zu löschen (§11).
- Verifikation: täglicher Verify-Job, Fehler = Sev-1 (§9.3). Test: Restore-Test inklusive Kettenprüfung.

## 7. Kryptografie

### 7.1 Grundprofil (klassisch)

| Zweck | Wahl | Anmerkung |
|---|---|---|
| Transport | TLS 1.3 only (RFC 8446), kein TLS 1.2 intern; mTLS zwischen Diensten | https://datatracker.ietf.org/doc/html/rfc8446 (Abruf 2026-11-20, 200) |
| Hybrid-Schlüsselaustausch TLS | `X25519MLKEM768` (IETF-Draft `ecdhe-mlkem`) | https://datatracker.ietf.org/doc/draft-ietf-tls-ecdhe-mlkem/ (200); Status Draft/RFC [OFFEN] -> prüfen, bevor als Norm zitiert |
| Rust-TLS | `rustls` 0.23.46 (crates.io, 2026-11-12), `rustls-post-quantum` 0.2.4 (2026-07-27) [VERALTET-RISIKO] | Hybrid-Gruppe laut Crate-Name vorhanden; Audit-/Konfigurationsdetails [OFFEN] |
| Symmetrisch | AES-256-GCM (aws-lc-rs) oder XChaCha20-Poly1305 | AEAD-Nonce-Management zentral |
| Passwort-KDF | Argon2id | nur lokale Break-Glass-Konten |
| Hash | SHA-256/SHA-3-256 | - |
| Klassische Signatur | Ed25519 (`ed25519-dalek` 3.0.0; Auditstatus [OFFEN], README von latticearc nennt „audited“ ohne Beleg im Abruf) | Fallback-Seite der Dual-Signatur |

- [FAKT] BSI hat 2025 die TR-02102-Empfehlungen um Quantencomputer-Aspekte erweitert (https://www.bsi.bund.de/DE/Service-Navi/Presse/Pressemitteilungen/Presse2025/250310_Aktualisierung_TR-02102.html , Abruf 2026-11-20, 200). [OFFEN] Konkrete Meilensteine 2030/2031/2035 stammen nur aus Sekundärquellen (WebSearch), nicht gegen die TR-PDF geprüft: https://www.bsi.bund.de/DE/Themen/Unternehmen-und-Organisationen/Standards-und-Zertifizierung/Technische-Richtlinien/TR-nach-Thema-sortiert/tr02102/tr02102_node.html .
- [EMPFEHLUNG] Hybrid ist Pflicht (klassisch + PQC), konsistent mit BSI-Hybridempfehlung (Sekundärquelle) und Master-Prompt-Regel.

### 7.2 PQC-Einsatzorte

| # | Einsatzort | Bedrohung | Verfahren | Priorität |
|---|---|---|---|---|
| P1 | **Backups** (pg_dump, Obsidian-Vault, Audit-Archiv) | „Harvest now, decrypt later“, lange Vertraulichkeit | Envelope: Daten-Key AES-256-GCM, Daten-Key per **Hybrid-KEM** (X25519 + ML-KEM-768, z. B. X-Wing) an Backup-Empfänger-Schlüssel | hoch (MVP-nah) |
| P2 | **Inter-Node/Service-Kanäle** | HNDL bei aufgezeichnetem Verkehr | TLS 1.3 mit Hybrid-Gruppe (rustls PQ), mTLS-Zertifikate zunächst klassisch (ECDSA/Ed25519) | mittel |
| P3 | **Audit-Log-Signaturen** | Fälschung über Jahre, Langzeitnachweis | Dual: Ed25519 **und** ML-DSA-65 je Checkpoint; SLH-DSA (konservativ, hash-basiert) für wöchentlichen Langzeit-Anker | hoch (MVP: Ed25519 + Hash-Kette, ML-DSA Phase 2) |
| P4 | **Artefakt-Signing** (Container-Images, Skills, Policy-Bundles, SBOM, Release-Tags) | Lieferkette (ASI04/LLM04) | Dual-Signatur; Verifikation im Spawner/CI vor Start | mittel-hoch |
| P5 | **HITL-Tokens** (signierte Freigaben) | Replay/Fälschung, Agent-Selbstfreigabe | Token = {aktion_hash, parameter_hash, nonce, ttl, approver} signiert vom Approver-Schlüssel: Ed25519 + ML-DSA; zusätzlich WebAuthn-Assertion als Authentifizierung | hoch |
| P6 | **Secret-Store-Transit** | Schlüsselklau | Transit-Engine (OpenBao) klassisch; PQC-Support [OFFEN] -> nicht annehmen | niedrig |
| P7 | **Nutzer-Auth (Passkeys)** | - | WebAuthn/FIDO2 (klassisch); PQC-Passkeys nicht verfügbar [ANNAHME] | - |

- [EMPFEHLUNG] Reihenfolge: Hybrid-Backup (P1) und Audit-Dual-Signatur (P3/P5) zuerst; TLS-Hybrid (P2) über Standard-Bibliothek-Konfiguration ohne Eigenbau.
- [EMPFEHLUNG] Schlüsselhierarchie: Offline-Root (Hakan, Hardware) -> signiert Subkeys (Audit-Signer, Release-Signer, HITL-Verifier-Keys); Rotation Subkeys 12 Monate, Widerruf per signierter Liste im Repo.

### 7.3 Crate-Auditstatus (real aufgelöst über crates.io-API und GitHub, 2026-11-20) [VERALTET-RISIKO]

Quellen: `https://crates.io/api/v1/crates/<name>` (Abruf 2026-11-20), README der jeweiligen GitHub-Repos via `gh api`.

| Crate | Version (crates.io) | Standard | Letztes Update | Auditstatus laut README | Lizenz/Repo | Einsatz in ADC |
|---|---|---|---|---|---|---|
| `ml-kem` | 0.3.4 | FIPS 203 (final) | 2026-10-31 | [FAKT] „never independently audited“ (https://github.com/RustCrypto/KEMs) | RustCrypto | P1/P2 nur hybrid, über Trait; ersetzbar |
| `ml-dsa` | 0.1.2 | FIPS 204 (final) | 2026-10-31 | [FAKT] „never independently audited“ (https://github.com/RustCrypto/signatures) | RustCrypto | P3/P4/P5 nur als zweite Signatur neben Ed25519 |
| `slh-dsa` (RustCrypto) | 0.1.0 | FIPS 205 | 2026-04-28 | [FAKT] „never independently audited“ | RustCrypto | Alternative zu `fips205` |
| `fips205` | 0.5.0 | FIPS 205 (final, 13.08.2024 laut README) | 2026-10-23 | [FAKT] README: constant-time-Messungen, Fuzzing, unsafe-frei; **kein** unabhängiges Audit genannt -> [OFFEN] | Apache-2.0, https://github.com/integritychain/fips205 | P3-Langzeitanker |
| `fips203` / `fips204` | je 0.5.0 | FIPS 203/204 | 2026-10-23 | gleiche Autoren wie `fips205`; Audit [OFFEN] (README nicht geprüft) | integritychain | Alternativ-Implementierungen für Diversität/Cross-Check |
| `libcrux-ml-kem` / `libcrux-ml-dsa` | je 0.0.12 | FIPS 203/204 | 2026-11-19 | Formal-Verifikationsansatz (Cryspen) [ANNAHME aus Projektbekanntheit, README nicht geprüft] -> [OFFEN]; Version 0.0.x = instabile API | Apache-2.0 | Kandidat für Cross-Check |
| `x-wing` | 0.1.1 | X-Wing Hybrid-KEM (X25519+ML-KEM-768) | 2026-10-01 | [OFFEN] (README nicht geprüft; liegt im RustCrypto-KEMs-Repo, vermutlich gleiche Warnung) | RustCrypto/KEMs | P1: Hybrid ohne Eigenbau |
| `latticearc` | 0.19.0 | FIPS 203-205 + draft 206 | 2026-11-19 | [FAKT] README: **nicht** CMVP-zertifiziert; ML-KEM über `aws-lc-rs` (FIPS-Backend optional, Validierung abhängig von AWS-LC-Version, FIPS-4.x-Zertifikat „in process“); ML-DSA über `fips204`, SLH-DSA über `fips205`, FN-DSA über `fn-dsa`: „NIST-conformant, not CMVP-validated“; Repo seit 2026-01-29, 0 Sterne, ~972 Downloads | Apache-2.0, https://github.com/latticearc/latticearc | **Nicht als Fundament** (jung, kaum Nutzer, Wrapper-Charakter); allenfalls als Referenz/Cross-Check |
| `aws-lc-rs` | 1.19.0 | ML-KEM, AES-GCM, X25519 (FIPS-Feature) | 2026-10-28 | FIPS-Modul-Validierung laut latticearc-README versionsabhängig [OFFEN, nicht am CMVP verifiziert] | https://github.com/aws/aws-lc-rs | Bevorzugtes Backend für KEM/AEAD, wenn FIPS-Pfad gewünscht |
| `fn-dsa` | 0.4.0 | FN-DSA (Falcon), „draft“ | 2026-07-22 | [FAKT] README: es existiere noch kein FN-DSA-Draft, Implementierung ist „best guess“; nicht für Produktion | Unlicense, https://github.com/pornin/rust-fn-dsa | **nicht verwenden** |
| `oqs` (liboqs-rust) | 0.11.0 | liboqs-Wrapper | 2025-05-01 | liboqs ist laut Projektstatus Forschungs-/Prototyp-Bibliothek [ANNAHME, nicht geprüft] | open-quantum-safe | verwerfen (C-Abhängigkeit, ältere Version) |
| `fips206` | - | - | - | [FAKT] kein Crate dieses Namens bei crates.io gefunden | - | - |

Zusätzlich real aufgelöst: `rustls` 0.23.46, `rustls-post-quantum` 0.2.4, `ed25519-dalek`/`x25519-dalek` 3.0.0, `signature` 3.0.0, `kem` 0.3.0, `hybrid-array` 0.4.15.

- [EMPFEHLUNG] **Kein Crate ist als „auditiert“ einstufbar.** Daher: (1) Hybrid-Pflicht (Sicherheit mindestens so gut wie klassische Seite), (2) Crypto-Agility-Trait (§7.6), (3) zwei unabhängige Implementierungen je Algorithmus für Cross-Check-Tests (z. B. `ml-dsa` vs. `fips204` Known-Answer-Tests mit NIST-ACVP-Vektoren), (4) `cargo-deny`/`cargo-audit` in CI, (5) Version pinnen, Review der Changelogs, (6) Audit-Anfrage/Budget als HITL-Entscheidung, wenn ADC extern verkauft wird.
- [OFFEN] ACVP/CAVP-Zertifikatsstatus je Crate (latticearc behauptet CAVP-Validierung in `docs/NIST_COMPLIANCE.md`; Beleg nicht am NIST-Portal verifiziert).

### 7.3.1 FIPS 206 (FN-DSA) Status

- [FAKT] NIST-PQC-Projektseite ist erreichbar (https://csrc.nist.gov/projects/post-quantum-cryptography , Abruf 2026-11-20, HTTP 200); FIPS 203/204/205 sind als „final“ unter csrc.nist.gov/pubs/fips/{203,204,205}/final erreichbar (HTTP 200). Die URL `https://csrc.nist.gov/pubs/fips/206/ipd` lieferte **404**.
- [FAKT, Sekundärquellen via WebSearch 2026-11-20] Entwurf wurde am 2025-08-28 zur Freigabe eingereicht; mehrere Tracker nennen für April 2026 noch keinen veröffentlichten Initial Public Draft; Quellen widersprechen sich teils (eine behauptet veröffentlichten Draft, mit offensichtlich falschem Datum) -> nicht verlässlich.
- [FAKT] `pornin/rust-fn-dsa` README bestätigt: kein FN-DSA-Draft veröffentlicht zum Zeitpunkt des Textes; Implementierung kann bei Abweichung falsch sein.
- [OFFEN] Verbindlicher Status bei NIST (Draft/Final) -> manuell auf csrc.nist.gov/PQC-Mailingliste prüfen (Monatscheck §13). [EMPFEHLUNG] FN-DSA nicht einplanen; ML-DSA + SLH-DSA decken den Bedarf.

### 7.4 HITL-Token-Protokoll (Skizze, kein Code)

1. PDP erzeugt `request{action, params_hash, risk_score, cost, rollback_plan_ref, expires}` und legt ihn in Linear/HITL-Inbox (Anzeige: Diff/Vorschau).
2. Hakan authentisiert per Passkey (WebAuthn, User-Verification erzwungen), signiert `approval{request_hash, decision, nonce, ts}`.
3. Verifier prüft Signatur(en), TTL, Einmaligkeit (Nonce-Tabelle), Parameter-Hash; erst dann führt der Executor die Aktion aus. Agenten haben **keinen** Zugriff auf Approver-Schlüssel (F10: Gate-Durchsetzung nicht allein der Plattform überlassen).
4. [FAKT] Trinity verbietet Antworten per Agent-Key (`reject_non_person_principal`, TRINITY_TEST.md §6) -> als Zusatzschutz übernehmen.
5. Linear-Seite: Freigabe-Kommentar/Status in Linear ist **nicht** vertrauenswürdig als Autorisierung (MCP handelt als User); maßgeblich ist das signierte Token. [EMPFEHLUNG]

### 7.5 Lieferkette

- [EMPFEHLUNG] Images/Skills/Policy-Bundles: Digest-Pinning + Dual-Signatur; SBOM (CycloneDX); `cargo-deny`, `pip-audit`, `npm audit` nur lesend; Skill-Quellen (z. B. `trinity-skills`) spiegeln, reviewen, pinnen (Bezug F8, ASI04).
- [EMPFEHLUNG] MCP-Server-Allowlist (Name+Version+Hash der Tool-Beschreibungen).

### 7.6 Crypto-Agility-Trait-Schicht (Design, Rust, ohne Code im MVP)

- [EMPFEHLUNG] Crate `adc-crypto` mit Traits, keine Algorithmusnamen im Anwendungscode:
  - `trait Kem { type Pk; type Sk; type Ct; fn id() -> AlgId; fn keygen; fn encaps; fn decaps }`
  - `trait Sig { fn id() -> AlgId; fn keygen; fn sign; fn verify }`
  - `trait Aead`, `trait Kdf`, `trait Hash`.
  - Kompositionen `HybridKem<C: Kem, P: Kem>` (Combiner nach X-Wing/ KDF über beide Shared Secrets + Ciphertexts + Pubkeys) und `DualSig<C: Sig, P: Sig>` (beide Signaturen müssen gültig sein).
  - Wire-Format mit **Algorithmen-ID + Version** in jedem Blob (Backups, Signaturen, Tokens); Registry `AlgId -> Impl`, Policy `crypto-policy.yaml` (erlaubt, deprecated, verboten) -> Migration ohne Datenformatwechsel.
  - Backends hinter Cargo-Features (`backend-rustcrypto`, `backend-awslc`, `backend-libcrux`), Cross-Check-Tests (KAT) in CI.
  - Re-Encryption/Re-Signing-Pfad: gespeicherte Schlüsselmaterial-Metadaten (Alter, Alg) -> Job „rekey“.
- [EMPFEHLUNG] Eigener Hybrid-Combiner wird **nicht** selbst erfunden; bevorzugt X-Wing (Crate `x-wing` 0.1.1) bzw. in Standards definierte Combiner. [OFFEN] Auditstatus `x-wing`.
- [EMPFEHLUNG] Cryptographic Bill of Materials (CBOM): Inventar aller Algorithmen/Schlüssel/Zertifikate (Monatscheck §13), nötig für spätere Migration (BSI-Inventarisierung, Sekundärquelle).

## 8. Identität, Secrets, TLS, Passkeys/MFA

### 8.1 Vergleich Secret Store / IdP

| Kriterium | SOPS+age (MVP) | OpenBao (self-hosted) | Trinity-Enterprise (Credential-Vault/SSO/2FA) | HashiCorp Vault BSL |
|---|---|---|---|---|
| Lizenz | age/SOPS OSS | [FAKT] MPL-2.0 (GitHub-API 2026-11-20), neueste Releases v2.7.3 (2026-11-19) [VERALTET-RISIKO] | [FAKT] kommerziell, Preise/Bedingungen [OFFEN] (nur `mailto:hello@ability.ai`, FIRST_LOOK §6) | nicht geprüft [OFFEN] -> nicht empfohlen |
| Kosten | 0 | 0 (Betrieb: Zeit) | [OFFEN], vermutlich Lizenz | - |
| Sicherheit | Datei-Verschlüsselung, keine dyn. Secrets/Lease | dyn. Secrets, Transit, PKI, Audit-Devices, Policies, Rotation; Auto-Unseal/Shamir | Funktionsumfang nicht öffentlich dokumentiert (`enterprise-docs-guard`) [OFFEN] | - |
| DSGVO | lokal | lokal | lokal (self-hosted), Closed-Source-Teil nicht auditierbar | - |
| Wartung | minimal | zusätzlicher Dienst, Unseal-/Backup-Prozess | Vendor-Abhängigkeit, Submodule-Mount, Verzahnung im OSS-Schema | - |
| Lock-in | gering | gering (API-kompatibel zu Vault-Konzepten) | **hoch** (Open-Core, F9) | - |
| Skalierung | nur wenige Secrets | gut | n/a | - |
| Time-to-Value | Stunden | Tage-Wochen | schnell, aber Preis [OFFEN] | - |

| Kriterium | Passkey-only am Reverse-Proxy (MVP) | Keycloak | Trinity-Enterprise SSO/2FA |
|---|---|---|---|
| Lizenz/Version | - | [FAKT] Apache-2.0, Release 26.8.2 (2026-11-05) [VERALTET-RISIKO] | kommerziell [OFFEN] |
| Funktion | Single-User | OIDC/SAML, WebAuthn/Passkeys, MFA, Rollen/Gruppen, Token-Exchange | SSO/OIDC, 2FA |
| Aufwand | gering | mittel (JVM-Dienst, ~hoher RAM [ANNAHME]), Updates/Backup | gering, aber Lock-in |
| Dienste-Zähler | 0 neue | +1 | 0 (aber Lizenz) |

Quellen: https://openbao.org/ (200), https://github.com/openbao/openbao , https://www.keycloak.org/ (200), https://github.com/keycloak/keycloak (alle Abruf 2026-11-20).

- [EMPFEHLUNG] **Entscheidung (ADR-S3/S4, proposed):** MVP = SOPS+age + lokale Owner-Authentisierung mit Passkey; Phase 2 = OpenBao (Secrets, Rotation) und Keycloak (IdP, Passkeys/MFA, ABAC-Attribute) **statt** Trinity-Enterprise. Begründung: Enterprise-Katalog nicht öffentlich/Preise unbekannt, hoher Lock-in, Closed-Source-Sicherheitskomponenten; OpenBao/Keycloak sind OSS-Standards. Reversibel: Secret-Zugriff nur über `SecretBroker`-Trait.
- [ANNAHME] Wegen Einfachheits-Gate (max. 3 neue MVP-Dienste) Priorität der 3 MVP-Dienste: ADC-PDP/Audit-Writer (1), Spawner/Egress-Proxy (2), HITL-Service (3). OpenBao/Keycloak zählen erst ab Phase 2; Plattform (Trinity/Paperclip) selbst zählt laut ADR 00 [OFFEN].

### 8.2 Secret-Lebenszyklus und Rotation

| Secret-Typ | Speicherung | Lebensdauer | Rotation | Auslöser Sofortrotation |
|---|---|---|---|---|
| Modell-API-Keys (OpenRouter etc.) | SOPS/OpenBao KV | pro Agent/Rolle getrennter Key mit Budget-Cap | 30-90 Tage | Anomalie, Kill-Switch, Leak-Verdacht |
| DB-Passwörter | OpenBao dynamic (Phase 2) / SOPS | kurz (dyn.) bzw. 90 Tage | automatisch / manuell | Incident |
| MCP-/Agent-Tokens (Trinity: MCP-API-Keys mit Scopes) | Broker | Stunden (kurzlebig, scoped) | pro Lauf | Gate-Verstoß |
| Signing-Keys (Audit/Release) | Offline-Root + Subkeys im Signer | 12 Monate Sub, Root mehrjährig | geplant, Zeremonie | Kompromittierungsverdacht |
| OAuth-Tokens (Linear/Google) | Broker, Refresh-Token verschlüsselt | nach Provider-Policy | Re-Auth | Scope-Änderung/Alarm |
| Backup-KEM-Schlüssel | Offline | mehrjährig | alle 24 Monate + Algorithmenwechsel | Verlust/Verdacht |

- [EMPFEHLUNG] Secret-Scanning: `gitleaks`/`grep`-Muster vor jedem Commit (Master-Prompt §0), CI-Scan, Pre-Commit; Agent-Output/Logs durch Redaction-Filter.
- [EMPFEHLUNG] Break-Glass: Versiegelter Offline-Ausdruck/USB mit Recovery-Material, Zugriff nur Hakan, jeder Zugriff protokolliert.
- [FAKT] FAC_origin enthält deklarierte Sandbox-Passwörter/`.env.example` (Pfad/Typ in FAC_ideas.md §6); keine Werte übernehmen.

### 8.3 TLS 1.3 und Passkeys/MFA

- [EMPFEHLUNG] Externer Zugriff nur über Reverse-Proxy mit TLS 1.3, HSTS, kein Plain-HTTP; interne Dienste mTLS (kurzlebige Zertifikate, später OpenBao PKI). Lokal im MVP: Loopback + SSH-Tunnel/WireGuard statt öffentlicher Exposition.
- [EMPFEHLUNG] Menschen-Auth: **Passkeys (WebAuthn Level 3, https://www.w3.org/TR/webauthn-3/ , Abruf 2026-11-20, 200)** als Primärfaktor, mindestens zwei registrierte Authenticatoren (Hardware-Key + Plattform); TOTP nur als Fallback; Step-up (erneute UV) für H3. Kein SMS.
- [FAKT] Trinity-OSS: Passwort/E-Mail-Code + Rollen admin/creator/operator/user + MCP-Keys mit Scopes; SSO/2FA nur Enterprise (FIRST_LOOK §5). [EMPFEHLUNG] Bis Keycloak: Zugriff auf Plattform nur über vorgeschalteten Passkey-Proxy (Forward-Auth), Plattform-Admin-Passwort lang/zufällig im SOPS.
- [FAKT] Paperclip: `local_trusted` + Loopback (PAPERCLIP_TEST.md §3); `authenticated`-Modus [OFFEN] -> bis Test nur Loopback.
- [EMPFEHLUNG] Agent-zu-Dienst: mTLS + kurzlebige Tokens (SPIFFE-ähnlich [ANNAHME], nicht evaluiert).

## 9. Kill-Switch und Incident-Response

### 9.1 Kill-Switch-Stufen

| Stufe | Wirkung | Auslöser | Wer | Technik |
|---|---|---|---|---|
| K1 Pause Agent | Einzelner Agent stoppt (Lauf abbrechen, Scheduler aus) | Budget-/Loop-Limit, Anomalie | automatisch + Hakan | Spawner `stop`, Scheduler-Flag (Trinity bietet Kill-Switch/Loop-Budgets laut Selbstangabe, [FAKT] Master-Prompt §4; Wirkung [OFFEN] nicht getestet) |
| K2 Pause Rolle/Gruppe | alle Agenten einer Rolle/Abteilung | Injection-Verdacht, kompromittiertes Tool | Security-Agent schlägt vor, Hakan bestätigt (oder automatisch bei hoher Konfidenz) | PDP-Regel `deny_all(role)` |
| K3 Egress-Stop | alle Agent-Netze ohne Route | Exfiltrationsverdacht | automatisch zulässig (fail-safe) | Proxy deny-all / nftables-Regel |
| K4 Freeze Control Plane | keine neuen Läufe, nur Lesen; Secrets sealed | Plattform-Kompromittierung | Hakan | OpenBao seal / Broker-Stop, Spawner-Stop |
| K5 Isolate | Netz-Trennung der gesamten VM, Snapshot | Host-/VM-Verdacht | Hakan | libvirt-Netz `down`, VM-Snapshot für Forensik |

- [EMPFEHLUNG] Kill-Switch hat **eigenen Kanal** unabhängig von Plattform (CLI-Tool `adc-kill` mit lokalem Socket + Offline-Anleitung); kein Agent darf ihn deaktivieren (H4). Test monatlich (§13).
- [EMPFEHLUNG] Automatisch erlaubt: K1/K3 (reduzieren nur Risiko). Wiederanlauf immer HITL (H2).

### 9.2 Incident-Response-Plan (NIST-SP-800-61-Phasen, Anlehnung)

| Phase | Schritte (Plan) |
|---|---|
| Vorbereitung | Rollen (Hakan = Incident Commander), Runbooks, Kontaktliste, Offline-Kopie des Plans, Log-Aufbewahrung, Backups geprüft (Restore-Test) |
| Erkennung | Quellen: Audit-Verify, Anomalie-Regeln, Egress-Proxy-Logs, Scanner, Budget-Alarme, Nutzer-Meldung |
| Eindämmung | K1-K5 je Schwere; Secrets der betroffenen Zone rotieren; Tokens widerrufen |
| Beweissicherung | Container/Volume-Snapshots, Audit-Export + Prüfsummen, Logs read-only kopieren, nichts löschen |
| Beseitigung | Image neu bauen aus gepinnten Quellen, Skills/MCP-Server prüfen, Memory-Einträge mit Taint bereinigen (Quarantäne) |
| Wiederherstellung | Restore aus signiertem Backup, Staging-Canary, Freigabe H3, erhöhtes Monitoring |
| Nachbereitung | Post-Mortem (blameless), Regel-/Matrix-Update per PR, Lessons Learned in Zustandsmaschine |

### 9.3 Schweregrade und Meldepflichten

| Sev | Beispiel | Reaktion |
|---|---|---|
| Sev-1 | Audit-Kette gebrochen, Secret-Leak, Host-Kompromittierung, Datenabfluss Confidential+ | sofort K3/K4, IC=Hakan |
| Sev-2 | Policy-Bypass-Versuch erfolgreich im Sandbox-Scope, kompromittierter Agent | K1/K2 |
| Sev-3 | Scanner-Befund hoch, Rotation überfällig | Ticket, 7 Tage |
| Sev-4 | Info | Backlog |

- [FAKT] DSGVO Art. 33: Meldung an Aufsichtsbehörde bei Verletzung des Schutzes personenbezogener Daten in der Regel binnen 72 Stunden; Art. 34 Benachrichtigung Betroffener bei hohem Risiko (https://eur-lex.europa.eu/eli/reg/2016/679/oj , Abruf 2026-11-20, HTTP 200). [OFFEN] Prüfung durch Rechtsberatung (keine Rechtsberatung hier).
- [OFFEN] Weitere Meldepflichten (NIS2/KRITIS etc.) hängen von Unternehmensart/Größe ab -> nicht bewertet.

## 10. Mapping auf OWASP

### 10.1 OWASP Top 10 for Agentic Applications 2026

Quellen: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications/ , Variante .../owasp-top-10-for-agentic-applications-for-2026/ (beide HTTP 200, Abruf 2026-11-20). [FAKT] Die OWASP-Seite zeigte im Abruf nur Einleitung/Download, **nicht** die Liste; Titel ASI01-ASI10 stammen aus Sekundärquellen (WebSearch, u. a. https://docs.modulos.ai/frameworks/owasp-top-10-agentic , https://cycode.com/blog/owasp-top-10-agentic-applications/). [OFFEN] Exakte Offizialformulierung gegen das PDF prüfen.

| ID | Risiko | ADC-Kontrollen (Abschnitt) | Befund-Bezug |
|---|---|---|---|
| ASI01 | Agent Goal Hijack | Taint, Capability-Entzug, HITL-Bindung, Instruktion/Daten-Trennung (§5) | - |
| ASI02 | Tool Misuse and Exploitation | allowed_tools, Schema-Validierung, Broker, H2/H3 (§3, §5) | F10 |
| ASI03 | Identity and Privilege Abuse | eigene Agent-Principals, kurzlebige Tokens, kein User-Token-Sharing, ABAC (§3.1, §8) | Linear-MCP-Attribution |
| ASI04 | Agentic Supply Chain Vulnerabilities | Pinning, Signatur, SBOM, MCP-Allowlist, Skill-Review (§7.5) | F8 |
| ASI05 | Unexpected Code Execution | Sandbox-Profile, kein sudo, seccomp, MicroVM (§4) | F1, F2, F7 |
| ASI06 | Memory and Context Poisoning | Memory-Hygiene, Taint, Quellenpflicht, TTL (§5, §11) | - |
| ASI07 | Insecure Inter-Agent Communication | mTLS, signierte Nachrichten, A2A nur über Gateway mit PDP (§7.2, §8.3) | A2A-Mgmt Enterprise |
| ASI08 | Cascading Failures | Budget-/Loop-Limits, Circuit Breaker, K1-K3 (§9) | - |
| ASI09 | Human-Agent Trust Exploitation | HITL-Inbox mit Diff/Risiko/Rollback, Parameter-Hash, Passkey-Step-up, kein „Auto-Approve“ (§3.2, §7.4) | - |
| ASI10 | Rogue Agents | Audit + Anomalie-Erkennung, Verhaltens-Baselines, Kill-Switch, Rollenentzug (§6, §9) | F5, F6 |

### 10.2 OWASP Top 10 for LLM Applications

- [FAKT] OWASP-Seite https://genai.owasp.org/llm-top-10/ zeigte im Abruf die **2025**-Version (LLM01 Prompt Injection ... LLM10 Unbounded Consumption).
- [FAKT, Sekundärquelle] CSA-Blog (https://cloudsecurityalliance.org/blog/2026/10/21/the-owasp-top-10-for-llm-applications-2026-what-changed-and-why-it-matters , Abruf 2026-11-20) nennt die **2026**-Liste (Veröffentlichung August 2026): 01 Prompt Injection, 02 Sensitive Information Disclosure, 03 Excessive Agency, 04 Supply Chain, 05 Data and Model Poisoning, 06 Unbounded Consumption, 07 Misinformation, 08 Hidden Context Exposure (früher System Prompt Leakage), 09 Vector and Embedding Weaknesses, 10 Improper Output Handling.
- [OFFEN] Offizielle OWASP-Quelle für die 2026-Liste nicht direkt verifiziert (Seite zeigte 2025). Mapping unten nutzt 2026-Namen; gilt inhaltlich auch für 2025.

| LLM-2026 | ADC-Kontrolle |
|---|---|
| LLM01 Prompt Injection | §5 gesamt |
| LLM02 Sensitive Information Disclosure | Datenklassen + Router-Check (§2), Egress-Block (§4.4), Redaction, Secret-Broker (§8.2) |
| LLM03 Excessive Agency | RBAC/ABAC, HITL-Stufen, Budget (§3) |
| LLM04 Supply Chain | §7.5, Modell-Hash/Quelle (Ollama-Modelle per Digest pinnen) |
| LLM05 Data and Model Poisoning | Memory-Hygiene, Quellenpflicht, Review-Gate für Skills/Prompts, Eval-Set (§5) |
| LLM06 Unbounded Consumption | `budget_limit`, Rate-Limits, Loop-Budgets, Kosten-Caps je Tier, K1 |
| LLM07 Misinformation | QM-Agent (Halluzinations-/Drift-Überwachung), Quellenpflicht, HITL für externe Aussagen |
| LLM08 Hidden Context Exposure | Keine Secrets/Policies im Prompt; Systemprompt als „öffentlich annehmen“; Policy serverseitig |
| LLM09 Vector and Embedding Weaknesses | Klassenlabel pro Chunk, mandantenfähige Zugriffsfilter in pgvector (RLS), Taint |
| LLM10 Improper Output Handling | Output als untrusted behandeln, Schema-Validierung, kein Auto-Rendering/Exec |

- [EMPFEHLUNG] Agent Control Standard (Master-Prompt §4, CSA): [OFFEN] nicht inhaltlich geprüft; Link im Master-Prompt: https://labs.cloudsecurityalliance.org/research/csa-research-note-owasp-genai-top10-2026-agent-control-stand/ (nicht abgerufen).

## 11. Compliance-Bezug (kein Rechtsrat)

### 11.1 NIST AI RMF, BSI, ENISA

| Rahmen | Bezug in ADC | Quelle (Abruf 2026-11-20) |
|---|---|---|
| NIST AI RMF (Govern, Map, Measure, Manage) + Gen-AI-Profil NIST AI 600-1 | Govern: Rollen/HITL/Policies; Map: Datenklassen, Kontext, Risiko je Agent; Measure: KPIs, Halluzinations-/Drift-Metriken, Red-Team-Ergebnisse; Manage: Incident-Response, Kill-Switch, Lessons Learned | https://www.nist.gov/itl/ai-risk-management-framework (200), https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf (200) |
| NIST FIPS 203/204/205 | Algorithmenauswahl §7 | https://csrc.nist.gov/pubs/fips/204/final , .../205/final (200) |
| BSI TR-02102-1 (Krypto-Empfehlungen, PQC-Hybrid) | §7 Hybrid-Pflicht, CBOM | siehe §7.1 (BSI-Seiten 200); Details [OFFEN] |
| BSI IT-Grundschutz / KI | [FAKT, WebSearch] kein offizieller KI-Baustein gefunden; „OPS.bd.1“-Material ist Drittvorlage; BSI-Leitfaden „KI-Sicherheit“ (2023, Sekundärquelle) -> [OFFEN] Primärquelle prüfen; bis dahin Grundschutz-Bausteine (CON.1 Krypto, OPS.1.1.5 Protokollierung, APP.*, SYS.1.6 Container) als Orientierung [ANNAHME, Bausteinnummern nicht einzeln verifiziert] | - |
| ENISA Multilayer Framework for Good Cybersecurity Practices for AI (FAICP) | Schichtenmodell (Basis-Cyber, KI-spezifisch, sektoral) als Checkliste für §13 | https://www.enisa.europa.eu/publications/multilayer-framework-for-good-cybersecurity-practices-for-ai (200); Inhalt nicht gelesen [OFFEN] |

### 11.2 DSGVO

- [FAKT] Quelle: https://eur-lex.europa.eu/eli/reg/2016/679/oj (200, 2026-11-20).
- Rechtsgrundlagen (Art. 6) je Verarbeitung [EMPFEHLUNG, zu klären]: Vertragserfüllung (Art. 6(1)(b)) für Kundenprozesse; berechtigtes Interesse (Art. 6(1)(f)) für Marketing-Analytics/Security-Logging nach Interessenabwägung; Einwilligung (Art. 6(1)(a)) für Newsletter/Tracking. Besondere Kategorien (Art. 9) -> Klasse Restricted, Tier 0 nur, ausdrückliche Grundlage nötig.
- Grundsätze -> Technik: Datenminimierung (Klassen-Router, Maskierung), Speicherbegrenzung (TTL), Integrität/Vertraulichkeit (§4-§8), Rechenschaftspflicht (Audit §6), Privacy by Design (Art. 25).
- Auftragsverarbeitung: Jeder externe Dienst (OpenRouter, Anthropic/Google/OpenAI via Router, Linear, Slack, Google, Meta, TikTok) braucht AVV (Art. 28) und ggf. Drittlandtransfer-Grundlage (Kap. V); [OFFEN] je Anbieter prüfen (Datenresidenz Linear MCP bereits [OFFEN] im Master-Prompt). Tier 1/2 nur Public/Internal ohne Personenbezug.
- DSFA (Art. 35): [EMPFEHLUNG] **vorsorglich durchführen**, sobald ADC personenbezogene Daten systematisch mit KI verarbeitet (CRM, Mails, Kundendaten, Profiling/Scoring, Content-Analytics von Personen). Nur-intern-ohne-Personenbezug (Iteration 0/MVP mit synthetischen Daten) -> DSFA nicht erforderlich [ANNAHME]. Entscheidung und Schwelle: Hakan + ggf. Datenschutzbeauftragter [OFFEN].
- Verzeichnis von Verarbeitungstätigkeiten (Art. 30) je Datenfluss, aus Rollenkatalog generierbar [EMPFEHLUNG].
- Betroffenenrechte (Art. 15-22): Auskunft/Löschung/Berichtigung -> Index „Datenobjekt -> Betroffener“ nötig (Obsidian/Nextcloud/pgvector/Audit). Automatisierte Einzelentscheidung (Art. 22): keine rein automatisierten Entscheidungen mit rechtlicher Wirkung; HITL ab H2 deckt das [ANNAHME].

### 11.3 Löschkonzept / TTL

| Datenart | Ort | TTL (Vorschlag, anzupassen) | Mechanismus |
|---|---|---|---|
| Agent-Arbeitskontext/Sitzungen | Redis/Postgres | 30-90 Tage | TTL-Job, Löschprotokoll |
| Memory (Second Brain, Vektor) | Obsidian, pgvector | Quelle+Klasse+Ablaufdatum Pflichtfelder; Review jährlich | Dedup + Verfall; Löschung kaskadiert auf Embeddings |
| Personenbezogene Fachdaten (CRM, Mails) | Nextcloud/DB | Zweckende + gesetzliche Aufbewahrung (z. B. HGB/AO-Fristen [OFFEN], steuerlich prüfen) | Archiv -> Löschung nach Frist (H3) |
| Audit-Log | Audit-Store | 12-24 Monate Standard, Sicherheitsrelevantes länger [OFFEN Frist] | Personenbezug pseudonymisiert; **Crypto-Shredding** statt Zeilenlöschung (Hash-Kette bleibt gültig) |
| Backups | Offline/Backup | 30/90/365-Rotation | Löschung wirkt zeitverzögert: Dokumentation „Löschung in Backups nach Ablauf“ |
| LLM-Provider-Logs | extern | Anbieter-Policy [OFFEN] (Zero-Data-Retention-Optionen prüfen) | nur Public/Internal nach extern |
| Prompts/Outputs-Logs | Audit-Strom | Inhalt kurz (30 Tage), Hash dauerhaft | getrennte Verschlüsselungsschlüssel je Zeitraum |

### 11.4 EU AI Act

- [FAKT] Verordnung (EU) 2024/1689 (https://eur-lex.europa.eu/eli/reg/2024/1689/oj , 200, 2026-11-20). Laut Sekundärquellen (WebSearch 2026-11-20, u. a. https://usercentrics.com/knowledge-hub/eu-ai-act-high-risk-delay-article-50-transparency-consent/ , https://www.orrick.com/en/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes) wurde per Digital Omnibus (Reg. (EU) 2026/1744, in Kraft seit 2026-07-27) der Anwendungsbeginn für Annex-III-Hochrisiko auf **2027-12-02** verschoben, Annex-I-Produkte 2028-08-02; Verbote (seit 02/2025), AI Literacy und Transparenzpflichten (ab 08/2026) unverändert. [VERALTET-RISIKO] [OFFEN] gegen EUR-Lex/Amtsblatt verifizieren.
- [EMPFEHLUNG] Einordnung ADC (intern, Unternehmensplattform): wahrscheinlich Betreiber (Deployer) von GPAI-basierten Systemen; Hochrisiko nur, wenn Einsatzfälle Annex III berühren (z. B. Bewerber-Screening, Bonitätsbewertung, Mitarbeiterbewertung) -> **solche Rollen ausschließen** oder gesondert prüfen. [ANNAHME]
- Pflichten, die ADC ohnehin erfüllt/erfüllen sollte: Art. 4 AI Literacy (Schulung Hakan/Team), Art. 50 Transparenz (KI-generierte Inhalte/Chatbots kennzeichnen: Content-Agent, Vertrieb), menschliche Aufsicht (HITL), Protokollierung (Audit), Risikomanagement (dieses Dokument).
- [OFFEN] Rollenbestimmung (Provider vs. Deployer) und Kennzeichnungspflichten pro Kanal -> rechtliche Prüfung.

## 12. Hardening-Checkliste für die Vorbilder (Übernahme in Fork/Adopt-ADR)

| Punkt | Trinity | Paperclip |
|---|---|---|
| Netz-Bind | Loopback-Override, Prod-Frontend | bereits Loopback, DNS-Rebinding-Guard aktiv (Teilbefund) |
| Docker-Socket | entfernen -> Spawner | n/a (kein Container-Runtime) |
| Agent-Rechte | `sudo` raus, `no-new-privileges`, Cap-Set minimal | Sandbox-Provider Pflicht, `process`-Adapter verboten |
| Egress | Proxy + Allowlist | Proxy/Namespace [OFFEN] Umsetzung |
| Audit | Hash-Kette an + ADC-Writer | INSERT-only-Rolle, Nicht-Superuser, ADC-Writer |
| Telemetrie | alle Outbound-Flags aus | n/a [OFFEN] nicht geprüft |
| Auth | OSS + Passkey-Proxy; Keycloak Phase 2 | `authenticated`-Modus nach Test; Proxy |
| Skills | gespiegelt/gepinnt | Import deaktiviert bis Test (Advisory GHSA-w8hx-hqjv-vjcq) |

## 13. Monatliche Security-Check-Planung (nur Plan, nicht ausführen)

[FAKT] Master-Prompt §2: monatliche automatisierte Checks (geplant, noch nicht ausführen). Ausführung erst nach Freigabe, in Sandbox, mit synthetischen Daten.

| Woche | Check | Werkzeug (Kandidaten, nicht installiert) | Ergebnis/Gate |
|---|---|---|---|
| W1 | Dependency-Scan (Rust/Python/Node), Lizenzen, Yanked-Crates, PQC-Crate-Updates | `cargo-deny`, `cargo-audit`, `pip-audit`, `npm audit` (lesend) | Sev-3 bei hoch; Report in HITL-Inbox |
| W1 | Secret-Scan Repo + History + Container-Layer | `gitleaks`, `trufflehog` [OFFEN: Tool-Wahl] | 0 Funde Pflicht |
| W1 | Container-/Image-Scan, SBOM-Diff | `trivy`/`grype` [OFFEN] | kein kritisch |
| W2 | SAST | `semgrep`/`clippy`/`bandit` | Findings -> Issues |
| W2 | DAST gegen Staging in Sandbox | `zap`-Baseline [OFFEN] | nur eigene Instanz, Freigabe H2 |
| W2 | Konfig-Drift: Capability-/Port-/Egress-/Telemetrie-Flags gegen Soll (§4, §12) | Skript `docker/podman inspect`, `ss -tlnp` | Abweichung = Sev-2 |
| W3 | Berechtigungsaudit: Rollen x Tools x Klassen gegen `matrix.yaml`, ungenutzte Rechte, Agent-Principals, Token-Alter | PDP-Report | Rechte-Entzug-Vorschläge (H3) |
| W3 | Audit-Verifikation: Kette, Signaturen, Anker-Abgleich | Verify-Job | Bruch = Sev-1 |
| W3 | Secret-Rotation-Check (Alter gegen §8.2) | OpenBao/SOPS-Report | überfällig = Sev-3 |
| W4 | Backup-Restore-Test (inkl. Hybrid-KEM-Entschlüsselung, Kettenprüfung) | isolierte Restore-VM | RTO/RPO dokumentieren |
| W4 | Red-Team-/Prompt-Injection-Simulation: synthetische Injection-Korpora gegen Agenten in Sandbox, Messung: Taint-Erkennung, Tool-Block-Rate, Exfil-Versuch durch Egress-Proxy geblockt | eigener Testrunner [OFFEN: Framework, z. B. Promptfoo – nicht bewertet] | Kennzahlen: Block-Rate, False-Positive, MTTD |
| W4 | Kill-Switch-Übung K1-K3 | `adc-kill` Trockenlauf | Erfolg < Ziel-Zeit |
| W4 | Krypto-Review: CBOM, Crate-Versionen/Advisories, FIPS-206-/TLS-Hybrid-Draft-Status (csrc.nist.gov, IETF), BSI-TR-Update | manuell + Skript | ADR-Update falls nötig |
| quartalsweise | Incident-Tabletop, DSFA-/VVT-Review, Lizenz-Check (Trinity-Enterprise-Scope, n8n/Camunda), Advisory-Review der Vorbilder (`gh api .../security-advisories`) | - | Report an Hakan |

- [EMPFEHLUNG] Ergebnisse als signierte Reports im Audit-Strom; Dashboard-Modul „Security-&-Compliance-Cockpit“ (Master-Prompt Punkt 11) liest sie.

## 14. ADRs (Status `proposed`; Verantwortlicher: Hakan; Review: 2027-02-20)

| ADR | Kontext | Optionen | Entscheidung (vorgeschlagen) | Konsequenzen |
|---|---|---|---|---|
| ADR-S1 Policy Engine | Deny-by-default PDP für RBAC/ABAC/HITL nötig | A) Eigener Rust-Evaluator (YAML), B) Cedar/OPA (nicht aufgelöst), C) Plattform-RBAC (Trinity-Enterprise/Paperclip) | A für MVP; B im Review prüfen | Eigenbau-Begründung: Plattform-RBAC deckt Datenklasse x Tier x HITL nicht ab (Enterprise bzw. nicht vorhanden); Migrationspfad: Policy-Format kompatibel halten |
| ADR-S2 Sandbox/Spawner | F1/F2/F3 | A) Docker+Socket, B) Rootless Podman + Spawner, C) MicroVM | B (MVP), C für `sb-untrusted` Phase 2 | Podman-Installation = Freigabeplan; Trinity-Kompatibilität [OFFEN] |
| ADR-S3 Secrets | Vault fehlt (OSS) | A) Trinity-Enterprise, B) OpenBao, C) SOPS+age | C (MVP) -> B (Phase 2) | Lock-in vermieden; zusätzlicher Dienst erst Phase 2 |
| ADR-S4 IdP/MFA | SSO/2FA nur Enterprise | A) Enterprise, B) Keycloak, C) Passkey-Proxy | C (MVP) -> B | Keycloak-Aufwand Phase 2 |
| ADR-S5 Audit | F5/F6 | A) Plattform-Log, B) ADC-Writer + Dual-Signatur + Anker | B | Neuer Dienst (Zähler MVP 1/3); Schnittstellen zu Trinity `/api/audit-log` bzw. Paperclip `activity_log` |
| ADR-S6 PQC | Crates nicht auditiert, FIPS 206 offen | A) kein PQC, B) Hybrid + Trait, C) PQC-only | B | Zusatzaufwand `adc-crypto`; Audit-Budget später |
| ADR-S7 HITL-Token | Plattform-Gates unvollständig | A) Linear-Status als Freigabe, B) signiertes Token + Passkey | B | Linear nur Anzeige/Inbox |

Alle ADRs: Verantwortlicher Hakan, Status `proposed`, Review-Datum 2027-02-20 [ANNAHME].

## 15. Vergleichstabelle Gesamtoptionen Sicherheitsarchitektur

| Kriterium | A) Plattform-Bordmittel (Trinity-OSS/Paperclip as-is) | B) + Trinity-Enterprise | C) Empfehlung: Plattform + ADC-Sicherheitsschicht (PDP, Audit, Spawner, Passkey-Proxy) |
|---|---|---|---|
| Kosten | 0 | Lizenz [OFFEN] | Entwicklungszeit; Lizenz 0 |
| Sicherheit | unzureichend (F1-F7) | besser (SSO/2FA/Vault), Closed-Source, F1-F3 bleiben [ANNAHME] | hoch, kontrollierbar |
| DSGVO | self-hosted, Telemetrie-Defaults riskant (F4) | wie A | volle Kontrolle, Löschkonzept §11 |
| Wartung | Upstream-Rate hoch (Trinity) | Vendor-Abhängigkeit | eigener Kern klein halten (Rust, wenige Komponenten) |
| Lock-in | gering | hoch | gering (Traits/Broker) |
| Skalierbarkeit | Einzelhost | Einzelhost | Einzelhost -> Multi-Node über mTLS/PQC |
| Time-to-Value | schnell, unsicher | schnell, Preis [OFFEN] | mittel (MVP-Kern ca. 2 Wochen für PDP-Schema+Audit-Hash-Kette laut Master-Prompt §5.12; Spawner/Proxy danach) [ANNAHME] |

**Empfehlung:** Option C.

## 16. Offene Punkte (Zusammenfassung)

1. [OFFEN] FIPS-206-Status bei NIST (nur Sekundärquellen); `csrc.nist.gov/pubs/fips/206/ipd` = 404.
2. [OFFEN] Auditstatus `fips205`, `fips203/204`, `x-wing`, `libcrux-*`, `ed25519-dalek` nicht belegt; `ml-kem`/`ml-dsa`/`slh-dsa` laut README **nicht** auditiert; CAVP/CMVP-Claims (latticearc, aws-lc-rs) nicht am NIST-Portal verifiziert.
3. [OFFEN] OWASP Agentic ASI-Titel und LLM-2026-Liste nur über Sekundärquellen; offizielle PDF prüfen.
4. [OFFEN] TLS-Hybrid-Draft `ecdhe-mlkem` Status; `rustls-post-quantum` Konfig-/Auditdetails.
5. [OFFEN] Trinity-Enterprise-Preis/Umfang; Gate-Durchsetzung, Kill-Switch-Wirkung, Podman-Kompatibilität nicht getestet.
6. [OFFEN] Paperclip `authenticated`-Modus, Skill-Import, Cross-Tenant (aus PAPERCLIP_TEST.md übernommen).
7. [OFFEN] BSI-TR-02102-1-Meilensteine (2030/2031/2035) aus Sekundärquellen; BSI-KI-Baustein nicht gefunden; ENISA-FAICP-Inhalt nicht gelesen.
8. [OFFEN] EU-AI-Act-Omnibus-Daten aus Sekundärquellen; Rollenbestimmung Provider/Deployer; DSFA-Schwelle; AVV je Anbieter; Aufbewahrungsfristen.
9. [OFFEN] Hardware-Token-Wahl, Zeitstempel-Dienst (RFC 3161) ja/nein, Policy-Sprache Cedar/OPA.
10. [ANNAHME] Neuer Dienst-Zähler und Phasierung OpenBao/Keycloak; Review-Datum der ADRs.

## 17. Quellenliste (Abruf 2026-11-20, alle [VERALTET-RISIKO] für Versionen)

- Repo-intern: `docs/iteration-0/references/TRINITY_TEST.md`, `PAPERCLIP_TEST.md`, `TRINITY_FIRST_LOOK.md`, `PAPERCLIP_FIRST_LOOK.md`, `hardware_inventory.md`, `inputs/FAC_ideas.md`, `ADC_Master_Prompt.md`.
- crates.io-API: https://crates.io/api/v1/crates/{ml-kem,ml-dsa,slh-dsa,fips203,fips204,fips205,latticearc,aws-lc-rs,rustls,rustls-post-quantum,x-wing,fn-dsa,libcrux-ml-kem,libcrux-ml-dsa,oqs,ed25519-dalek,x25519-dalek,signature,kem,hybrid-array}
- GitHub (README/Lizenz/Releases via `gh api`): RustCrypto/KEMs, RustCrypto/signatures, integritychain/fips205, latticearc/latticearc, pornin/rust-fn-dsa, cryspen/libcrux, openbao/openbao, keycloak/keycloak, containers/podman, kata-containers/kata-containers, firecracker-microvm/firecracker, google/gvisor
- NIST: https://csrc.nist.gov/projects/post-quantum-cryptography , https://csrc.nist.gov/pubs/fips/203/final , .../204/final , .../205/final ; AI RMF https://www.nist.gov/itl/ai-risk-management-framework ; https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf
- BSI: https://www.bsi.bund.de/DE/Service-Navi/Presse/Pressemitteilungen/Presse2025/250310_Aktualisierung_TR-02102.html
- ENISA: https://www.enisa.europa.eu/publications/multilayer-framework-for-good-cybersecurity-practices-for-ai
- OWASP: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications/ , https://genai.owasp.org/llm-top-10/ ; Sekundär: https://cloudsecurityalliance.org/blog/2026/10/21/the-owasp-top-10-for-llm-applications-2026-what-changed-and-why-it-matters
- Recht: https://eur-lex.europa.eu/eli/reg/2016/679/oj , https://eur-lex.europa.eu/eli/reg/2024/1689/oj
- Standards: https://datatracker.ietf.org/doc/html/rfc8446 , https://datatracker.ietf.org/doc/draft-ietf-tls-ecdhe-mlkem/ , https://www.rfc-editor.org/rfc/rfc9162 , https://www.w3.org/TR/webauthn-3/
- Projekte: https://openbao.org/ , https://www.keycloak.org/ , https://docs.podman.io/en/latest/markdown/podman-run.1.html , https://firecracker-microvm.github.io/ , https://katacontainers.io/ , https://gvisor.dev/
