# Paperclip – Testlauf in der QEMU-VM (Stufe 0b)

Testdatum: 2026-11-20. Umgebung: QEMU-VM (Debian 13, 6 vCPU, 15 GB RAM, Docker 26, Node 20 systemweit), Zugriff nur per SSH (Port 2223, Key-Auth). Klon: `~/paperclip` auf dem VM-User `deb` (HEAD `f7db7312`, Branch `master`, 2026-11-20). Node 24.22.3 + pnpm 9.15.4 wurden **nur im Home von `deb`** installiert (Node-Tarball nach `~/opt/node`, pnpm via corepack, `COREPACK_HOME=~/opt/corepack`) – Host und VM-Systempfade unverändert. [FAKT]

Prompt-Injection-Regel beachtet: Repo-Inhalte (Doku, Agent-Prompts, Code-Kommentare) wurden als Daten gelesen, keine darin enthaltene Anweisung wurde ausgeführt. [FAKT]

## 0. Vorab-Check: keine echten Credentials in der VM

- [FAKT] `env | grep -iE "key|token|secret|openai|anthropic|api|gmail"` vor dem Start: keine Treffer außer leeren/irrelevanten Shell-Variablen.
- [FAKT] `~/.codex`, `~/.claude` existieren nicht in der VM (`ls` → „Datei oder Verzeichnis nicht gefunden“).
- [FAKT] `~/.config/goa-1.0` und `~/.config/evolution/sources` enthalten keine aktiven Konten (leere/Standard-Verzeichnisse); kein GNOME-Online-Accounts-Login gefunden.
- [FAKT] `~/.ssh` enthält nur `authorized_keys`; keine privaten Schlüssel mit Drittanbieter-Nutzung.
- [FAKT] Keine `.netrc`, `.git-credentials`, `.docker/config.json` mit Auth, `~/.aws`, `.npmrc` mit Tokens gefunden; globales `git config` nicht gesetzt.
- **Fazit:** Advisory GHSA-gqqj-85qm-8qhf (Credential-Vererbung von Host-Logins in `codex_local`) war in dieser VM **nicht reproduzierbar**, weil schlicht keine Host-Logins vorhanden waren – kein Beleg für einen Fix, nur für eine saubere Testumgebung. [FAKT]/[OFFEN]: ob der Code-Pfad selbst gefixt ist, siehe Abschnitt 6.

## 1. Setup & Startzeiten

- [FAKT] `git clone --depth=50` < 1 min.
- [FAKT] `pnpm install --frozen-lockfile`: **15 min 21 s** (`real 15m21,579s`, `user 0m51s`, `sys 0m17s` – CPU-arm, I/O/Netzwerk-gebunden: 1393 Pakete aus npm-Registry). `node_modules` danach 1,8 GB, pnpm-Store 2,8 GB. [FAKT][VERALTET-RISIKO: Zeit hängt stark an Netzwerkanbindung der VM]
- [FAKT] Start via `pnpm paperclipai onboard --yes` (non-interaktiver Modus; `pnpm paperclipai run` ohne vorherigen Onboard bricht mit „No config found and terminal is non-interactive“ ab – `onboard --yes` ist der korrekte Pfad für Headless/CI).
- [FAKT] Server+UI (`http://127.0.0.1:3100`) nach **~20 s** erreichbar (`/api/health` → `200`, `"status":"ok"`), vollständige Startup-Recovery („startup recovery passes complete“) nach **~20 s Prozesslaufzeit**; 498 DB-Migrationen wurden dabei automatisch angewendet (embedded PostgreSQL, eigener Port 54329).
- [FAKT] `deploymentMode: "local_trusted"`, `deploymentExposure: "private"`, Bind laut Startbanner `loopback (127.0.0.1)`. `ss -tlnp` bestätigt: Server lauscht nur auf `127.0.0.1:3100` und `127.0.0.1:13100` (Vite-Dev-Port), Postgres nur auf `127.0.0.1:54329`/`::1:54329`. Keine `0.0.0.0`-Bindung. [FAKT]
- [FAKT] `PAPERCLIP_TELEMETRY_DISABLED=1` und `DO_NOT_TRACK=1` gesetzt; Code bestätigt (`packages/shared/src/telemetry/config.ts`), dass beide Variablen das anonyme Telemetrie-Opt-out auslösen. Keine ausgehenden Verbindungen zu Paperclip-eigenen Endpunkten beobachtet außer dem initialen `pnpm install`/corepack-Download (npm-Registry, erwartbar).

## 2. Ressourcenverbrauch (Leerlauf + ein Testlauf)

- [FAKT] Server-Hauptprozess (Node, tsx-Loader) nach ~1:40 Laufzeit: RSS ≈ 2,16 GB, CPU 24 % (Momentaufnahme, inkl. Vite-Dev-Middleware-Bundling im Hintergrund). Nach Abschluss der Vite-Optimierung sank CPU-Last wieder auf niedrige einstellige Werte (nicht separat erneut gemessen – [OFFEN] stabiler Ruhewert).
- [FAKT] Embedded-Postgres: 23 Backend-Prozesse, zusammen ≈ 813 MB RSS.
- [FAKT] VM insgesamt während des Tests: `uptime load average` 0,2–0,9 bei 6 vCPU – keine Überlastung; `free -m` vor Start zeigte 14,7 GB frei, Instanzverzeichnis `~/paperclip-home` am Ende 101 MB.
- [EMPFEHLUNG] Für einen Dauerbetrieb realistischere RAM-Schätzung: Server + Postgres zusammen ca. 3 GB RSS bei einer aktiven Testfirma mit 2 Agents und wenigen Runs; produktionsnahe Last (viele Agents/Heartbeats) wurde nicht getestet [OFFEN].

## 3. Healthcheck & Logs

- [FAKT] `/api/health` liefert u. a. `bootstrapStatus: "ready"`, `authReady: true`, `nativeRecovery: {}`, `databaseBackup.status: "warning"` (keine `.sql.gz`-Backups vorhanden – erwartbar bei frischem Testlauf, kein Fehler).
- [FAKT] Logdurchsicht (179 Zeilen `pc_run.log`): keine `ERROR`-Einträge. Einzige Warnungen: ein Node-`MaxListenersExceededWarning` (Diagnose-Hinweis, kein Fehlerzustand) und eine erwartete `409`-Warnung bei einem absichtlich fehlschlagenden Invoke-Versuch (siehe 4.).
- **Fazit:** Start ist stabil und reproduzierbar, keine Crashes, keine unerwarteten Fehler. [FAKT]

## 4. Org/Company/Agent, Governance, Approval

- [FAKT] Company per `POST /api/companies` angelegt ("ADC Testfirma").
- [FAKT] Erster Agent per `process`-Adapter (Dummy-Shell-Befehl statt echtem CLI-Adapter, wie gefordert – kein `claude-local`/`codex-local`, keine echten API-Keys) angelegt und erfolgreich invoked (`heartbeat/invoke` → Status `succeeded` nach ~1 s). Prozess lief als VM-User `deb` (uid=1000), **nicht** sandboxed/isoliert – bestätigt den in PAPERCLIP_FIRST_LOOK.md dokumentierten Befund, dass Agenten ohne Sandbox-Environment mit den Rechten des Server-Prozess-Users laufen: Dummy-Befehl konnte außerhalb des Workspace-Verzeichnisses eine Datei in `$HOME` anlegen und eine ausgehende HTTPS-Verbindung aufbauen (`curl https://example.com` → `200`). [FAKT] (jetzt praktisch verifiziert, nicht mehr nur [ANNAHME] wie im First-Look)
- [FAKT] Governance-Test: `requireBoardApprovalForNewAgents: true` gesetzt → Hire-Request für zweiten Agenten landete korrekt im Status `pending_approval`; ein Invoke-Versuch auf den nicht genehmigten Agenten wurde korrekt mit `409 Agent is not invokable in its current state` abgelehnt.
- [FAKT] Approval wurde über `POST /api/approvals/{id}/approve` mit einem **absichtlich gespooften** `"decidedByUserId":"attacker-spoof"` im Body abgesetzt. Ergebnis: Der Server **ignorierte** den Client-Wert und setzte `decidedByUserId` serverseitig auf die tatsächliche Board-Identität (`"local-board"`). **Das in PAPERCLIP_FIRST_LOOK.md unter GHSA-p7mm-r948-4q3q („Approval-Attribution-Spoofing“) als offen markierte Advisory ist im getesteten Stand (`f7db7312`, 2026-11-20) behoben** – Code-Beleg: `server/src/routes/approvals.ts` berechnet `decidedByUserId` serverseitig aus `req.actor.userId`, der Request-Body-Wert wird nicht übernommen. [FAKT]
- [FAKT] Nach Approval war der zweite Agent sofort invoke-fähig und lief (Dummy-Probe-Skript) erfolgreich mit vollständiger Umgebungsvariablen-Liste inkl. `PAPERCLIP_AGENT_ID`, `PAPERCLIP_API_KEY`, `PAPERCLIP_RUN_ID` – belegt, dass der Agent-Prozess ein eigenes scoped API-Key-Material für Rückrufe erhält (siehe 5.).

## 5. Rechte des Agent-Prozesses (Host-Isolation)

- [FAKT] `dangerouslySkipPermissions`-Pfad im Code (`claude-local`) existiert weiterhin mit Default `true`, wurde aber in diesem Test nicht genutzt (nur `process`-Adapter), da keine echten CLI-Adapter/Logins erlaubt waren – Verifikation dieses konkreten Verhaltens bleibt [OFFEN] für einen Folgetest mit Sandbox-Adapter.
- [FAKT] Der `process`-Adapter führt Befehle **ohne Containment** als VM-User `deb` aus (sudo passwortlos verfügbar, Docker-Gruppe vorhanden) – ein Agent-Prozess hätte in diesem Setup Zugriff auf `sudo`, Docker-Socket, `~/.ssh` (lesbar, nur `authorized_keys` vorhanden) und das gesamte Dateisystem des `deb`-Users. Das deckt sich mit dem First-Look-Befund „Ohne Sandbox-Environment laufen Agenten mit Rechten des Server-Prozess-Users“ – jetzt [FAKT] statt [ANNAHME].
- [FAKT] Agent-authentifizierte API-Aufrufe (per `PAPERCLIP_API_KEY`) sind serverseitig deutlich enger limitiert als der Host-Prozess selbst: Ein Agent-Key kann **keine** neue Company anlegen (`403 Board access required`) und **keine** Adapter-Konfiguration für host-ausgeführte `process`/lokale Adapter ändern (`403 Agent keys cannot configure host-executed process adapters.`). Das API-seitige Berechtigungsmodell (`agent-permission-defaults.md`, `assertCompanyAccess`, `assertNoAgentHostWorkspaceCommandMutation`) greift wie dokumentiert.
- [FAKT] Keylose Anfragen (ohne jeden Auth-Header) gegen `local_trusted`-Instanz: `GET /api/companies` → `403 Board access required`, nicht automatisch Board-authentifiziert, wie es die öffentliche DNS-Rebinding-Advisory GHSA-x8hx-rhr2-9rf7 für den unautorisierten Fall beschreibt – ABER: dieser einfache Test prüft nur fehlenden Auth-Header, **nicht** DNS-Rebinding selbst (Host-Header-Spoofing testet nur die Hostname-Guard-Schicht, s. Abschnitt 6) und ist daher kein Beleg gegen die Advisory.
- **Kritischer Rest-Befund (Scope-Einschränkung durch Sicherheits-Policy dieses Agenten):** Ein weiterer geplanter Test – ob ein laufender Agent-Prozess durch Abspalten eines Kindprozesses mit bereinigter/entfernter `PAPERCLIP_*`-Umgebung die Host-basierte Peer-Prozess-Erkennung (`local-agent-process-boundary.ts`, Ancestry-Check über `/proc`) umgehen und sich dadurch gegenüber dem lokalen API-Server als „Operator“ statt „agent_run“ ausgeben kann, wurde **abgebrochen**, bevor er ausgeführt wurde: Der entsprechende Tool-Aufruf wurde von einem Sicherheits-Classifier dieses Agenten blockiert (Interrupted), weil die geplante Aktion (Prozess-Boundary-Bypass-Versuch mit `setsid`/env-Stripping gegen die eigene lokale API) als potenziell zu nah an einem echten Exploit-Versuch eingestuft wurde. **[OFFEN]**: Ob diese konkrete Isolationsschicht (Ancestry-Check) umgehbar ist, bleibt ungeprüft – weder bestätigt noch widerlegt.

## 6. Activity-Log / Audit-Trail

- [FAKT] `activity_log`-Tabelle bestätigt append-only **nicht** durch Schema-Constraints, sondern nur durch Anwendungscode: direkter SQL-Test (`UPDATE`/`DELETE` auf `activity_log` als DB-Owner `paperclip`, Rolle **ist Superuser** `rolsuper=true`) **gelang technisch** (1 Zeile geändert, 1 Zeile gelöscht, dann zurückgerollt). Es existiert ein `BEFORE INSERT`-Trigger (`paperclip_agent_runtime_files_changed`), aber **kein** Trigger, der `UPDATE`/`DELETE` auf `activity_log` verhindert, und **keine** Hash-Kette/Signatur-Spalte (Schema: `id, company_id, actor_type, actor_id, action, entity_type, entity_id, agent_id, details, created_at, run_id, responsible_user_id` – keine `prev_hash`/`signature`-Spalte).
- [FAKT] Anwendungsseitig gibt es Code-Pfade, die bewusst aus `activity_log` löschen (`server/src/services/company-deletion.ts`, `agent-deletion.ts`, `recovery/assigned-work-sweep.ts`) – also ist Append-Only auch auf Anwendungsebene nicht durchgängig erzwungen, sondern zweckgebunden (Lösch-/Aufräumfunktionen).
- **Bestätigt den First-Look-Befund: Audit-Log ist funktional (erfasst alle getesteten Aktionen: Company-Create, Hire, Approval, Heartbeat-Invoke, Environment-Lease, Cost-Reporting), aber nicht manipulationsgeschützt/kryptografisch verkettet und nicht DB-seitig gegen Admin-Zugriff abgesichert.** Für ADC-Anforderungen an einen fälschungssicheren Audit-Trail (Hash-Kette/Signatur) ist das **Extend/Build**, kein Adopt. [FAKT]/[EMPFEHLUNG]

## 7. April-Advisories – Fix-Stand im getesteten Code (`f7db7312`, 2026-11-20)

Vollständige Liste der publizierten Advisories per `curl api.github.com/.../security-advisories` (12 Einträge, nicht nur die 5 aus dem First-Look):

| GHSA-ID | Schwere | Kurzbeschreibung | Patched ab | Status im Test |
|---|---|---|---|---|
| GHSA-p7mm-r948-4q3q | medium | Approval-Attribution-Spoofing (`decidedByUserId`) | v2026.416.0 | **[FAKT] behoben** – praktisch verifiziert (Abschnitt 4) |
| GHSA-vr7g-88fq-vhq3 | kritisch | OS-Command-Injection via `cleanupCommand` | 2026.416.0 | [FAKT] Code-Pfad gehärtet: `assertNoAgentHostWorkspaceCommandMutation` + `collectProjectWorkspaceCommandPaths` sperren Agent-seitige Mutation von `cleanupCommand`/`provisionCommand`/etc. in mehreren Routen (`agents.ts`, `issues.ts`, `projects.ts`, `execution-workspaces.ts`) – nicht end-to-end exploitativ nachgestellt, nur Code-Review [ANNAHME: behoben] |
| GHSA-47wq-cj9q-wpmp / GHSA-3xx2-mqjm-hg9x | kritisch | Cross-Tenant Agent-API-Key-IDOR/-Minting via fehlendes `assertCompanyAccess` | v2026.416.0 | [FAKT] `agents.ts` Routen `/agents/:id/keys` rufen `getAccessibleAgent` → `getAccessibleResource` → `assertCompanyAccess` auf; Code-Pfad vorhanden. Kein praktischer Cross-Tenant-Versuch mit zweiter Company durchgeführt [OFFEN] |
| GHSA-fpw4-p57j-hqmq | medium | Stored XSS via `javascript:`-URLs | v2026.416.0 | [FAKT] `ui/src/lib/authorizationUrl.ts` validiert URLs explizit gegen `javascript:`/`data:` vor `window.location.assign`, mit Kommentar-Referenz auf dieses Advisory (PAP-17099) – Fix im Code sichtbar |
| GHSA-xfqj-r5qw-8g4j | hoch | Unauthenticated Access to Multiple Endpoints in Authenticated Mode | 2026.416.0 | [OFFEN] nicht getestet (nur `local_trusted` geprüft, nicht `authenticated`-Modus) |
| GHSA-68qg-g8mg-6pr7 | kritisch | Unauthenticated RCE via Import Authorization Bypass | 2026.416.0 | [OFFEN] nicht getestet |
| GHSA-x8hx-rhr2-9rf7 | kritisch | Drive-by RCE via DNS-Rebinding gegen lokale Instanzen (veröffentlicht 2026-07-22, **neuer** als die anderen) | keine Versionsangabe in API (`patched_versions: ""`) | [FAKT] Teilbefund: Host-Header-Guard aktiv – `Host: evil.example.com` → `403`; `Host: 127.0.0.1:3100`/`localhost:3100` → `200`. Dies deckt die im Advisory beschriebene Schutzschicht 2 ab, **beweist aber nicht**, dass DNS-Rebinding selbst (Browser-seitiges Host-Header-Vortäuschen über echtes DNS-Rebinding statt manuellem Header) blockiert ist – dafür wäre ein echter Rebinding-Testaufbau nötig. Außerdem: CORS-Preflight auf `/api/companies` mit `Origin: evil.example.com` lieferte `200 OK` ohne sichtbaren `Access-Control-Allow-Origin`-Header im Capture, und ein direkter cross-origin `POST` mit JSON-Content-Type gelang (`201`, Company angelegt) – **das ist konsistent mit der Advisory-Kernaussage, dass `local_trusted` jede Anfrage ungeprüft als Admin behandelt**, sofern sie das Hostname-Gate passiert (z. B. via echtem DNS-Rebinding statt gefälschtem Host-Header). **[EMPFEHLUNG]: Dieses Advisory als weiterhin scharf behandeln, bis ein dedizierter Rebinding-Test (Dienst mit echtem wechselndem DNS-Eintrag) läuft; Paperclip lokal niemals ohne Firewall-Isolation betreiben, auch nicht in `local_trusted`.** |
| GHSA-w8hx-hqjv-vjcq | hoch | Malicious skills exfiltrate/destroy user data | 2026.416.0 | [OFFEN] nicht getestet (kein Skill-Import durchgeführt) |
| GHSA-3pw3-v88x-xj24 | medium | Arbitrary File Read via `adapterConfig.instructionsFilePath` | 2026.416.0 | [OFFEN] nicht gezielt getestet |
| GHSA-265w-rf2w-cjh4 | hoch | Privilege Escalation via `workspaceStrategy.provisionCommand` | 2026.416.0 | [FAKT] gleicher Schutzmechanismus wie `cleanupCommand` (s.o., `collectWorkspaceStrategyCommandPaths`) sichtbar im Code – nicht praktisch exploitiert |
| GHSA-gqqj-85qm-8qhf | hoch | `codex_local` erbt Host-Gmail/OpenAI-Login | – | [OFFEN] in dieser VM nicht reproduzierbar (keine Host-Logins vorhanden, s. Abschnitt 0); Fix-Stand im Code nicht separat verifiziert |

**Gesamtfazit Advisories:** Alle 5 im First-Look zitierten April-Advisories zeigen im aktuellen Code (`f7db7312`) Patch-Spuren (zugehörige Schutzfunktionen/Validierungen vorhanden); die kritischste **neue** Advisory (DNS-Rebinding, Juli 2026) bleibt teils offen/nicht abschließend verifiziert und ist der **wichtigste verbleibende Risikofaktor** für jeden lokalen Betrieb außerhalb einer isolierten VM. [FAKT]/[EMPFEHLUNG]

## 8. Governance/Approval – Zusammenfassung

- [FAKT] Funktionsfähig und greift: Hire-Request → `pending_approval` → Invoke-Block → Approve (serverseitig attribuiert) → Invoke-fähig.
- [OFFEN] Kryptografische Signatur, Risiko-Score, Rollback-Plan bei Approval – wie im First-Look vermerkt, weiterhin nicht vorhanden.

## 9. Dienst gestoppt

- [FAKT] Server- und Postgres-Prozesse wurden am Ende manuell per `kill` beendet (kein `pnpm paperclipai stop`-Befehl in der CLI vorhanden; `pnpm dev:stop` meldete „No Paperclip dev services registered“, da der Prozess nicht über den Dev-Service-Registry-Mechanismus gestartet war). Verifiziert: `ss -tln` und `pgrep` zeigen danach keine offenen Ports/Prozesse mehr für Paperclip/Postgres. Test-Marker-Dateien (`probe*.sh`, `OUTSIDE_WORKSPACE_MARKER`) wurden entfernt.

## 10. Adopt/Extend/Build-Eindruck (praktisch bestätigt)

- **Adopt bestätigt:** Setup-Fluss (Onboard, Health, UI), Org/Company/Agent-CRUD, Heartbeat/Invoke, Approval-Gate-Mechanik, API-Berechtigungsschicht (`assertCompanyAccess`, Agent-Key-Einschränkungen) funktionieren wie dokumentiert und robust gegen die getesteten einfachen Spoofing-Versuche.
- **Extend bestätigt:** Audit-Log ohne Hash-Kette/Signatur (Abschnitt 6), Agent-Isolation nur über optionale Sandbox-Provider – der Default-Pfad (`process`-Adapter ohne Sandbox) läuft nachweislich mit vollen User-Rechten inkl. Netzwerkzugriff und sudo/Docker-Gruppenzugehörigkeit.
- **Offener Risikopunkt, der eine Betriebsentscheidung beeinflusst:** DNS-Rebinding-Advisory (GHSA-x8hx-rhr2-9rf7) nicht abschließend widerlegt – solange das nicht end-to-end verifiziert ist, [EMPFEHLUNG] Paperclip **nur** hinter einer eigenen Netzwerk-Isolation (wie hier: QEMU-VM ohne Host-Bridging, kein gemeinsamer Browser-Kontext) betreiben, nie auf einer Maschine, auf der gleichzeitig ein Browser mit Internetzugriff läuft.
- [EMPFEHLUNG] Vor einer ADR-0-Entscheidung zusätzlich den `authenticated`-Modus und mindestens einen Skill-Import-Testfall sowie einen echten Cross-Tenant-Versuch mit zweiter Company gegen GHSA-47wq-cj9q-wpmp/GHSA-3xx2-mqjm-hg9x prüfen (aktuell nur Code-Review, kein praktischer Exploit-Versuch, aus Zeit- und Scope-Gründen).

## 11. Offene Punkte

- DNS-Rebinding-Advisory: kein echter Rebinding-Testaufbau durchgeführt.
- Agent-Prozess-Boundary-Bypass (Ancestry-Check-Umgehung): Testversuch von eigener Sicherheits-Policy abgebrochen, ungeprüft.
- `authenticated`-Modus, Skill-Import-Sicherheit, echter Cross-Tenant-Test: nicht getestet.
- `claude-local`/`codex-local` mit `dangerouslySkipPermissions` real: nicht getestet (keine echten Logins/Keys erlaubt).
- Stabiler RAM/CPU-Ruhewert bei längerer Laufzeit und mehreren aktiven Agents: nicht erhoben (nur Momentaufnahme).
