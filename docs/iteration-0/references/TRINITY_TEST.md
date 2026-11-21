# Trinity v1.0.5 – Testbetrieb in der QEMU-VM

Stand: 20.11.2026. Ergebnis eines praktischen Tests; Gegenprüfung zu den [OFFEN]-Punkten in `TRINITY_FIRST_LOOK.md`.
Quelle: `https://github.com/Abilityai/trinity`, Tag `v1.0.5`, Commit `87e21ffabb1488f17e47aeb423c06c3d3bcee842` (Datum 17.11.2026) [VERALTET-RISIKO].

## 1. Testumgebung und Grenzen

- [FAKT] Gast: Debian 13 (Kernel 6.12.117), 6 vCPU, 15,6 GiB RAM, 96 GB Disk, Docker 26.1.5, Compose 2.26. Zugriff nur per SSH; Arbeitsverzeichnis `~/trinity` (Paperclip/`~/paperclip`/Port 3100 nicht angefasst).
- [FAKT] Keine echten Credentials: `.env` mit lokal per `openssl rand` erzeugten Wegwerf-Werten (Admin-Passwort `dummy-…`), kein Anthropic/OpenAI/Gemini-Key, keine Mail-/Slack-/OAuth-Konten. Keine Secret-Werte ausgegeben.
- [FAKT] Outbound-Funktionen in `.env` abgeschaltet: `DO_NOT_TRACK=1`, `OPERATOR_INTAKE_ENABLED=false`, `BUG_REPORTING_ENABLED=false`, `VITE_BUG_REPORTING_ENABLED=false`, `ASK_TRINITY_ENABLED=false`, `TELEMETRY_SHARING_ENABLED=false`, `TEMPLATE_REGISTRY_ENABLED=false`, `OTEL_ENABLED=0`.
  [OFFEN] Defaults in `.env.example` sind dagegen **an** (`OPERATOR_INTAKE_*`, `TELEMETRY_SHARING_*` -> `intake.abilityai.dev`, `BUG_REPORTING`, `TEMPLATE_REGISTRY` -> raw.githubusercontent.com); Dateninhalt der Telemetrie wurde nicht geprüft. Ohne Abschalten würde Trinity standardmäßig nach außen senden.
- [FAKT] Port-Mapping auf Loopback erzwungen per `docker-compose.override.yml` (`ports: !override`): Backend 127.0.0.1:8000, Frontend 127.0.0.1:8081 (statt 80), Vector 8686, OTel 4317/4318/8889/13133, MCP 8080 (via `MCP_BIND_ADDRESS=127.0.0.1`), Redis 6379 (im Compose bereits loopback). `docker ps` bestätigt: alles `127.0.0.1`.
  [FAKT] Ohne Override bindet das Standard-Compose Backend (8000), Frontend (80), Vector (8686), OTel-Ports auf **alle Interfaces**.
- [ANNAHME] Installationsweg: manuell (`.env` + `docker compose up -d --build`) statt `install.sh`/`start.sh` (Curl-pipe-bash vermieden, Port-Kontrolle nötig). Dev-Compose (Default), nicht `docker-compose.prod.yml`/`--hosted`.

## 2. Befehle und Messwerte

```
git clone --depth 1 --branch v1.0.5 https://github.com/Abilityai/trinity ~/trinity
cd ~/trinity   # .env + docker-compose.override.yml (s. o.)
docker compose up -d --build
docker build -t trinity-agent-base:latest -f docker/base-image/Dockerfile docker/base-image
```

| Messgröße | Wert |
|---|---|
| `compose up -d --build` (Erststart, Build + Pull, Netz der VM langsam) | **23 min 20 s** (`time`: real 23m20s); Healthy ca. 1 min nach Build-Ende |
| Base-Agent-Image `trinity-agent-base:latest` (separat, nicht Teil von `compose up`) | **120 s** Build, 2,14 GB |
| Images: backend 1,51 GB, frontend 745 MB, mcp-server 360 MB, scheduler 194 MB | `docker system df`: Images 3,47 GB (vor Agent-Image) |
| Volumes nach Start | 521 MB (11 Volumes) |
| RAM Ruhe, 8 Platform-Container | backend 239 MiB, **frontend 997 MiB** (Vite-Dev-Server, Limit 2 GiB), vector 67, mcp 49, scheduler 39, postgres 37, otel 29, redis 8 = ca. **1,5 GiB** |
| RAM mit 1 laufendem Dummy-Agent | Agent 59 MiB (Limit 1 GiB); VM gesamt benutzt ca. 3,0 GiB (inkl. Page Cache, `free`) |
| CPU Ruhe | alle < 0,3 %; Load Average 0,3–0,5 |
| Health | backend `{"status":"healthy"}` (:8000/health), vector `{"ok":true}` (:8686/health), mcp 200 (:8080/health), frontend 200; Compose-Healthchecks: postgres, redis, backend, scheduler, mcp, vector `healthy` |

- [FAKT] Der 23-min-Wert wird von apt (Debian-Mirror) und pip im Image-Build dominiert, zusätzlich lädt der Backend-Build ein HuggingFace-Modell (Embedding, ohne `HF_TOKEN`). Das ist eine Netzabhängigkeit zur Buildzeit; [ANNAHME] mit `--hosted`-Prebuilt-Images (GHCR) deutlich schneller, nicht getestet.
- [EMPFEHLUNG] Planungswert Ruhebetrieb: ca. 2 GiB RAM Plattform + je Agent Limit (Default `cpu 2 / 4g`, Template-Werte bis 4g); Referenz in der Doku „min. 8 GB“ ist für Plattform ohne Agentenlast großzügig. Unter Last nicht gemessen ([OFFEN]; ohne Modell-Key keine echte Agentenlast möglich).

## 3. Blocker / Reparaturen (max. 2)

1. [FAKT] `docker compose up` baut `trinity-agent-base` **nicht**. Folge: der beim Erststart automatisch angestoßene Default-Seed (System „acme“ mit scout/sage/scribe + „Cornelius“) schlug fehl (`404 ... images/create ... trinity-agent-base:latest`, `Default system seed FAILED: 0 agents created`). Das Plattform-System meldete das korrekt als zwei **Inbox-Alerts** (`Cornelius seed failed`, `Default system seed failed`), Backend blieb healthy. Reparatur 1: Base-Image manuell gebaut (`start.sh` macht das sonst in `build-base-image.sh`); danach Agent-Erzeugung ok. Der Seed wurde nicht wiederholt ([OFFEN] ob ein erneuter Seed per UI/API möglich ist).
2. [FAKT] Fehler-Reparatur 2 nicht nötig. Eine API-Anfrage mit Template `local:sleep-echo` + Override `memory=1g` schlug mit 400 fehl (Template nennt `512m`, API erlaubt nur 1g/2g/4g/…) – Testartefakt, Agent anschließend ohne Template erzeugt. [OFFEN] ob Template-Default `512m` über die UI erzeugbar ist (Doku-/Validierungs-Inkonsistenz möglich).

## 4. Logs

- [FAKT] backend: 12 ERROR-Zeilen insgesamt, alle aus dem fehlgeschlagenen Seed (fehlendes Base-Image). Zusätzlich `WARNING fleet-image: could not read trinity-agent-base:latest`; harmloses passlib/bcrypt-Trap (`error reading bcrypt version`, Traceback beim Start, Admin-Anlage danach ok).
- [FAKT] scheduler, vector, otel-collector, frontend: keine Fehler. mcp-server: nur Verbindungsfehler beim `docker compose down` (Backend weg).
- [FAKT] Backend-Start: `Created admin user 'admin'`, `setup_completed=true`; `Trinity Enterprise submodule not present — OSS-only build`; `/api/version` -> `edition: oss`, `enterprise_features: []`, Runtimes `claude-code, gemini-cli, codex`.

## 5. Login, Erstkonfiguration, Agent

- [FAKT] Login ohne externe Dienste: `POST /api/token` (Form `username`/`password`) liefert JWT. Admin kommt aus `ADMIN_USERNAME`/`ADMIN_PASSWORD` der `.env`; Setup-Wizard wird damit geschlossen („#2381 … unauthenticated first-run wizard is now closed“). Unauthentifizierte API-Aufrufe: `401 Not authenticated`. Kein Anthropic-Key nötig zum Start.
- [FAKT] Dummy-Agent `dummy-echo` (ohne Template, cpu 1, 1g) per `POST /api/agents` angelegt; Container `agent-dummy-echo` lief in < 20 s, SSH-Port 127.0.0.1:2227->22.
- [FAKT] Chat/Ausführung ohne Key: `POST /api/agents/dummy-echo/chat` -> `503 … Authentication failure: Not logged in · Please run /login`. Die Plattform leitet Auftrag und Fehler sauber weiter, **echte Agentenläufe sind ohne Modell-Zugang nicht testbar** ([OFFEN]: Verhalten von Gate-Hook, Inbox-Asks durch Agent, Kosten-Tracking, Subscription-Rotation).
- [FAKT] Frontend/UI nicht per Browser getestet, nur HTTP 200; die Funktionstests liefen über die REST-API.

## 6. Audit-Log, Gate, Inbox

- [FAKT] **Audit** (`/api/audit-log`, `/stats`, `/verify`, `/hash-chain/enable`, `/export`): Einträge für `system/startup`, `authentication/login_success`, `agent_lifecycle/create`, `configuration/skill_gate_set`, `operator_queue/answered`, `execution/chat_started`. Hash-Kette ist **opt-in** und nach `POST /hash-chain/enable` aktiv; `POST /verify?start_id=1&end_id=50` -> `valid:true, status: verified_partial` (die 2 Einträge vor Aktivierung `skipped_unhashed`). Nur Hash-Kette (keine Signatur) – bestätigt [OFFEN] aus FIRST_LOOK Z. 32 (Code nicht auf ML-DSA/Ed25519 gegrepped).
  [FAKT] Auffällig: Login-Eintrag hat `actor_type=system`, `actor_id=trinity-system` statt Nutzer; bei Benutzeraktionen `actor_type=user`.
  [EMPFEHLUNG] Hash-Kette für ADC von Anfang an aktivieren und extern anker/signieren; sie ist rein lokal und ohne Signatur nicht manipulationssicher gegen DB-Admin.
- [FAKT] **Inbox** (`/api/operator-queue`): Die 2 Seed-Fehler erschienen als `alert/high`-Items (Absender `trinity-system`); `POST /{id}/respond` (`{"response":"acknowledged"}`) setzte Status `acknowledged`, Stats aktualisiert (`avg_response_seconds` 267,8), Audit-Eintrag `operator_queue/answered`. Antworten ist laut Code nur für Personen, nicht Agent-Keys (`reject_non_person_principal`).
- [FAKT] **Gate** (`/api/agents/{agent}/skill-gates/{skill}`): `PUT {"approver":"primary","deadline_hours":2}` -> gespeichert, Audit `skill_gate_set`, Warnung `approver_unassigned` (`approver_reachable:false, unfilled`). Gate ist ein **Skill-Gate** (Freigabe, bevor ein Agent einen bestimmten Skill laden darf), geprüft über `POST /api/skill-gate/check` mit dem Agent-Key aus dem In-Container-Hook. [OFFEN] Durchsetzung (Blockieren + Wartezeit + Inbox-Eintrag) nicht ausgelöst, da ohne Modell kein Skill-Aufruf. [FAKT] Kein allgemeines Gate für „Aktion X mit Kosten/Risiko Y“ (Risiko-/Kostenscore) in der API gefunden – deckt sich mit FIRST_LOOK Z. 71.

## 7. Docker-Socket und Container-Rechte (`docker inspect`)

| Container | privileged | User | cap_drop / cap_add | security_opt | Mounts (Auszug) |
|---|---|---|---|---|---|
| backend | nein | `trinity` + group_add 115 (= Socket-GID) | ALL / – | no-new-privileges | **`/var/run/docker.sock` (rw=false), `./src/backend`->`/app` rw**, Volumes data/logs/archives/agent-configs |
| vector | nein | root (leer), group 1000 | ALL / – | no-new-privileges | **`/var/run/docker.sock` (rw=false)**, Logs-Volume |
| scheduler | nein | `trinity` | ALL / – | no-new-privileges | nur `/data` |
| mcp-server | nein | `node` | ALL / NET_BIND_SERVICE | no-new-privileges | keine |
| frontend | nein | (root, leer) | ALL / – | no-new-privileges | `./src/frontend` rw (Dev-Server, 1 GiB RAM) |
| otel-collector | nein | 10001 | ALL / – | no-new-privileges | Config ro |
| redis / postgres | nein | Image-Default | **keine cap_drop** (redis ohne security_opt) | postgres: no-new-privileges | Daten-Volumes |
| agent-dummy-echo | nein | `developer` (uid 1000, Gruppe sudo) | ALL / NET_BIND_SERVICE, SETGID, SETUID, CHOWN, SYS_CHROOT, AUDIT_WRITE, DAC_OVERRIDE, FOWNER, KILL (= „Full“-Set) | nur `apparmor:docker-default` | nur Workspace-Volume `/home/developer` + Config-Bind (ro), `/tmp` tmpfs `noexec,nosuid,512m` |

- [FAKT] Bestätigt: **Backend und Vector mounten den Docker-Socket**; `:ro` schränkt die API nicht ein -> Backend-Kompromittierung = Host-Root-Äquivalent (Backend kann beliebige Container starten). Gegenprüfung zu FIRST_LOOK Z. 39 bestätigt (hier: Docker im Gast, Wegwerf-VM).
- [FAKT] Bestätigt: **keine `privileged`-Container, kein DinD**, keine Devices/GPU, keine `SYS_ADMIN`/`NET_ADMIN`; Agent-Capability-Set entspricht `capabilities.py` (Full-Set, da Standard). Schließt OFFEN-Punkt 2 (FIRST_LOOK Z. 108) für Rechte teilweise; Egress-Regeln siehe unten.
- [FAKT] Agent-Container: **kein Docker-Socket** (`/var/run/docker.sock` fehlt), CapEff 0 für uid 1000, aber `sudo -n true` **funktioniert ohne Passwort** und `NoNewPrivs: 0` (kein `no-new-privileges` bei Agenten) -> root im Container mit Full-Cap-Set möglich (DAC_OVERRIDE, CHOWN, SETUID usw.). Eskalation auf Host nicht versucht. [EMPFEHLUNG] Für ADC: `sudo` im Agent-Image entfernen und `no-new-privileges` ergänzen.
- [FAKT] **Agent-Egress offen**: aus dem Agent-Container `https://example.com` -> HTTP 200; Backend erreichbar (`http://backend:8000/health` -> 200, Agent-Netz `trinity-agent-network`). Es gibt keine Egress-Beschränkung/Proxy in der Standardkonfiguration -> Schließt OFFEN-Punkt „Agent-Container-Netz-Egress“ (FIRST_LOOK Z. 108): **kein Egress-Filter**. [EMPFEHLUNG] ADC braucht Egress-Allowlist (Tier/Datenklasse).
- [FAKT] Backend/Frontend/MCP hängen alle am `trinity-agent-network` (172.28.0.0/16), d. h. Agenten erreichen das Backend und das MCP direkt; Redis/Postgres/Scheduler/Vector nur im Plattform-Netz (Agenten erreichen Redis nicht, per Netzzuordnung; aktiv nicht per Verbindungsversuch getestet [OFFEN]).
- [FAKT] Postgres: kein Host-Port; Redis nur 127.0.0.1. Im Compose ist Postgres Pflicht (Doku-Hinweis in `docker-compose.yml` zu SQLite->Postgres-Migration); FIRST_LOOK nennt noch SQLite in `/data` – **Abweichung**: v1.0.5 verlangt `POSTGRES_PASSWORD` und startet `trinity-postgres` (Postgres-Image-Tag nicht geprüft).
- [FAKT] Dev-Compose mountet Quellcode rw (`./src/backend:/app`, `./src/frontend:/app`) und startet Vite-Dev-Server; [EMPFEHLUNG] für Betrieb `docker-compose.prod.yml`/`--hosted` verwenden (nicht getestet).

## 8. Weitere Beobachtungen

- [FAKT] CORS: Antwort mit `access-control-allow-credentials: true` (Origin-Handling nicht weiter geprüft). `/docs` (OpenAPI/Swagger) unauthentifiziert erreichbar (200).
- [FAKT] Mit Skill-Gate-Default „primary approver“ ohne Rollenbesetzung ist die Freigabekette zunächst unerreichbar (`approver_unassigned`) – Konfigurationsaufwand für Abteilungen/Rollen.
- [FAKT] Fehlende Teile ohne Modell-Key nicht testbar: Cornelius/Default-Seed, Chat, Execution-Audit-Details, Slack/Telegram/Voice, A2A, Skills-Source (`github.com/abilityai/trinity-skills @ v0.5.0`, beim Start als Default eingetragen; Abruf bei Syncs [OFFEN]).

## 9. Aufräumen

- [FAKT] `docker compose down` ausgeführt, `agent-dummy-echo` gestoppt (nicht gelöscht); alle 12 Volumes bleiben erhalten (u. a. `trinity_postgres-data`, `agent-dummy-echo-workspace`). Netzwerke entfernt. `~/trinity` inkl. `.env` (Dummy-Werte, chmod 600) und Override bleibt in der VM. Port 3100/`~/paperclip` unberührt.

## 10. Bewertung: Adopt / Extend / Build

- [EMPFEHLUNG] **Extend (Trinity als Referenz/Teil-Basis), kein Adopt 1:1.** Begründung: Laufen, Health, Admin-Login, Agent-Lifecycle, Inbox, Audit mit Hash-Kette und Skill-Gates funktionieren ohne Cloud und ohne Enterprise-Code (`edition: oss`) – real gemessen. Aber: Docker-Socket im Backend (Host-Root-äquivalent), offener Agent-Egress, `sudo` ohne Passwort im Agent, kein Risiko-/Kostenscore-Gate, keine Signaturen (nur Hash-Kette), keine lokalen Modelle/Datenklassen/Tier-Routing, Abteilungen nur als Tags. Diese Lücken sind im OSS-Kern nicht geschlossen und müssten in ADC ergänzt werden (Policy-Layer, Egress-Filter, Signatur/Anker, Model-Router).
- [ANNAHME] Aufwand/Time-to-Value: Plattform in < 30 min lauffähig, Betrieb (inkl. Base-Image) in einer isolierten VM unkompliziert; Rest hängt von Modellzugang ab.
- [EMPFEHLUNG] Nächste Schritte (Iteration 0b): (1) mit Wegwerf-/Testkey (nur nach Freigabe) Gate-Durchsetzung und Agent-Ask prüfen; (2) `prod`/`--hosted`-Variante und Egress-Härtung testen; (3) Telemetrie-Payload des `TELEMETRY_SHARING` und `OPERATOR_INTAKE` prüfen, bevor man sie nicht abschaltet; (4) Lizenz/Namensrechte/Enterprise-Preise (FIRST_LOOK OFFEN 5).
