# Fortschritt Iteration 1 (Zwischenstand WP1-WP3, WP5)

Stand 2026-11-20. Alle Befehle in der QEMU-VM (`~/adc-build`, Rust 1.100.0 via rustup im Home von `deb`). Nichts committet.

| WP | Befehl | Ergebnis |
|---|---|---|
| WP1 | `cargo fmt --check` | ok |
| WP1 | `cargo clippy --workspace -- -D warnings` (auch `--all-targets`) | ok |
| WP1 | `cargo deny check` | advisories/bans/licenses/sources ok (nur Warnungen "license-not-encountered") |
| WP1 | `cargo audit` | exit 0, 55 Crates, keine Vulnerabilities (advisory-db 1555 Eintraege) |
| WP1 | `gitleaks dir` / `gitleaks git` (v8.30.1, Checksumme geprueft, `--redact`) | no leaks (Arbeitsbaum; 2 Commits) |
| WP1 | Grep nach Key-/Token-Mustern | keine Treffer |
| WP2 | `python3 -I -m unittest discover -s tests/schema -p "test_*.py"` | 9 Tests ok; Metavalidierung (Draft 2020-12) der 3 Schemas ok; Agent >=12, Role 8, Policy 10 negative Faelle + semantische Negativfaelle |
| WP3 | `cargo test --workspace` | 9 Tests ok (`tests/audit_tamper.rs`: intakt, leer, Trigger, Payload-Manipulation, Hash-Neuberechnung ohne Key, geloeschte Zeile, fremder Key, CLI Exit 0/1/2) |

AK1 und AK2 belegt (siehe Tests). Krypto-Crates/Auditstatus: `SECURITY/crypto-notes.md`. Offen: `pip-audit`/`ruff` (kein Python-Paket in WP1-3), CODEOWNERS-Pruefung, `cargo deny` im CI nur als Geruest (GitHub-Action nicht ausgefuehrt).

## WP5 Ollama-Routing (2026-11-20, VM, nichts committet)

| WP | Befehl | Ergebnis |
|---|---|---|
| WP5 | `cargo test --workspace` | 18 Tests ok (9 audit, 8 `tests/router_confidential.rs`, 1 live ignoriert) |
| WP5 | `cargo test --test router_confidential -- --ignored --nocapture` (VM -> `http://10.0.2.2:11434`) | `qwen3.5:4b` generate -> "Hallo!"; `bge-m3` embed -> 1024 Dim.; Audit-Kette (4 Eintraege) verifiziert; Dummy-Prompt, keine Realdaten |
| WP5 | `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings` | ok |
| WP5 | `cargo deny check` / `cargo audit` | advisories/bans/licenses/sources ok / exit 0 (62 Crates) |
| WP5 | `gitleaks dir` (v8.30.1, `--redact`) | no leaks. Hinweis: ein Sync kopierte versehentlich `.env` in `~/adc-build` (VM, Fund dort); VM-Kopie per `shred -u` entfernt, danach sauber. Host-`.env` unveraendert, nie gelesen |

Umfang: `services/adc-core/src/router/{mod.rs,classes.rs,client.rs}`. Neue Abhaengigkeit: `serde_json` (MIT/Apache, JSON-Bau/-Parse; HTTP-Client bewusst ueber `std::net::TcpStream`, HTTP/1.0, nur `http://`, nur `/api/generate` + `/api/embed`, kein reqwest/TLS-Stack). Hinter Trait `LlmClient` (Mock in Tests).

Verhalten: Datenklasse x Tier wie `policy.example.yaml` (T0 fuer alle Klassen; T1 nur Public und nur mit HITL, sonst deny; T2 deny). Tier 1/2 im MVP hart inaktiv (`tier_inactive_mvp`). Fehlende/unbekannte Klasse = Blockade; deklarierte Klasse unter Mindestklasse (`floor_class`) = hoehere gilt. Endpoint-Allowlist exakt `http://10.0.2.2:11434`. Modelle nur `qwen3.5:9b` (Default), `qwen3.5:4b` (Fast), `bge-m3` (Embed). Audit (Ed25519, bestehende Kette): `route_decision` je Entscheidung (auch deny), `model_call` je Aufruf (Prompt nur als SHA-256 + Laenge); Audit-Fehler = kein Aufruf.

AK5 belegt: `confidential_never_reaches_tier1_or_tier2`, `misclassification_floor_wins`, `unknown_or_missing_class_is_blocked`, `external_tiers_inactive_in_mvp`, `endpoint_outside_allowlist_is_blocked_and_audited`. AK8 fuer Routing belegt: `every_decision_and_call_is_audited_and_signed`.

Offen/Annahmen: Restricted/Secret auf T0 werden vom Router erlaubt; das HITL-Gate H1 laut Policy (`Restricted read`) ist nicht im Router, sondern Aufgabe des PDP/WP4. Policy ist im Router als Tabelle gespiegelt (kein YAML-Parser, keine Zusatz-Dependency); Laden aus YAML spaeter. Tests wurden zusammen mit der Implementierung geschrieben, nicht strikt Red-Green.

## WP6 Paperclip + 2 Agenten read-only (2026-11-20, nur VM, nichts committet)

| WP | Befehl | Ergebnis |
|---|---|---|
| WP6 Pin | `git ls-remote --tags origin`, GitHub `releases/latest`, `git fetch --depth=50 origin tag v2026.1117.0`, `git checkout --detach v2026.1117.0`, `pnpm install --frozen-lockfile` | Pin `v2026.1117.0` = `c0f13289…` (neuester Release, 2026-11-18; leichtgewichtiges, unsigniertes Tag). Install 6 min 20 s. Details `infrastructure/vm/paperclip.pin`. Frischer Instanz-Home `~/paperclip-wp6-home` (alter Stand `f7db7312` + `~/paperclip-home` unveraendert) |
| WP6 Vorab-Check | `env \| grep -iE "key\|token\|secret\|openai\|anthropic\|api\|gmail\|aws\|google\|linear\|smtp\|mail\|proxy"`; Existenz `~/.codex ~/.claude ~/.aws ~/.netrc ~/.git-credentials ~/.docker/config.json ~/.npmrc ~/.config/gh`; `~/.ssh`; `git config --global` | keine Treffer; `~/.ssh` nur `authorized_keys`; `~/.config/goa-1.0` leer, `evolution/sources` nur `system-proxy.source`. Hinweis: In der VM laeuft ein `firefox-esr` mit Internet-Egress (siehe Risiken) |
| WP6 Rollback (G5) vor Config-Aenderung | `tar` von `~/paperclip-home` (Dienst gestoppt) + `sha256sum` | `~/adc-rollback/paperclip-home-pre-wp6.tar` sha256 `63fff362…614d74`. Weitere Punkte: `wp6-home-clean-config.tar` (manifest `104184a4…`), `wp6-home-after-run.tar` (manifest `f52345c7…`) |
| WP6 Modus | `doctor -d ~/paperclip-wp6-home`; `GET /api/health`; `ss -tlnp`; Config-Pruefung | `deploymentMode=authenticated`, `exposure=private`, `bind=loopback`; lauscht nur `127.0.0.1:3100/13100/54329` und `[::1]:54329`; `telemetry.enabled=false`, `updates.checkEnabled=false`, Prozess-Env `PAPERCLIP_TELEMETRY_DISABLED=1 DO_NOT_TRACK=1`; Secrets (`BETTER_AUTH_SECRET`, Agent-JWT, master.key) lokal zufaellig generiert, 0600, nur in VM; Board-Konto Dummy `board@adc.invalid` |
| WP6 Agenten | `POST /api/companies/{id}/agent-hires` (research, qm); `POST /api/approvals/{id}/approve` als Board; `POST /api/agents/{id}/heartbeat/invoke` | Beide `adapterType=process` (`/usr/bin/python3 ~/adc-wp6/adc_ollama_agent.py --role research\|qm`), `canCreateAgents=false`, `canCreateSkills=false`, kein `dangerouslySkipPermissions`, kein claude_local/codex_local. `requireBoardApprovalForNewAgents=true`: Hire -> `pending_approval`, Invoke vor Approval `409`, Approval durch Board-User (`decidedByUserId` = Board). Runs `succeeded` (exit 0). Ergebnisse als Markdown in `~/adc-wp6/out/`: `research` (`qwen3.5:9b`), `qm` (`qwen3.5:4b`), Dummy-Eingaben `~/adc-wp6/inputs/`. Wrapper: `infrastructure/vm/adc_ollama_agent.py` |
| WP6 Egress (AK4, G6) | `infrastructure/vm/egress-check.sh 420 …` (Lauf mit Agenten-Invokes + Restore/Neustart) und `egress-check.sh 50` mit qm-Invoke | Beide Laeufe: 0 `VIOLATION`; einziges externes Ziel eines Scope-Prozesses `10.0.2.2:11434` (ALLOW); sonst nur `10.0.2.2:67` (DHCP) und SSH-Rueckkanal (INFO). Kein externer Modellaufruf. Grenze: Polling 0,2 s, kein tcpdump in der VM, der erste 420-s-Lauf endete wegen Ueberschreiben des Skripts mit Syntaxfehler im Summary (Log-Datei vollstaendig, 0 Verstoesse); Abschlusslauf sauber, exit 0 |
| WP6 Rollback-Test (G5) | `rollback-test.sh snapshot/restore`, `export-json`, `db-dump`, Portability-Export + `POST /api/companies/import` | Restore clean-config: `RESTORE PASS` (manifest `104184a4…`), Restore after-run: `RESTORE PASS` (manifest `f52345c7…`); danach startet Paperclip, Company + 2 Agenten + Board-Session vorhanden. JSON-Export (companies, agents, issues, approvals, activity + sha256) und Portability-Export in `~/adc-rollback/export-json/`; SQL-Dump `paperclip-20261120-233334.sql.gz` (266 KB, enthaelt die Testfirma); Re-Import in neue Company `ADC WP6 Reimport` ok (Agenten danach `paused`). Audit-Kette von `adc-core` nicht beteiligt (WP7) |
| WP6 AK6 | API-Abfrage der Agent-Configs; `grep -nE "subprocess\|os.system\|socket\|requests\|smtplib\|shutil\|unlink\|exec\|eval" adc_ollama_agent.py`; `grep -rnEi "smtp\|sendmail\|reqwest\|curl\|webhook\|slack\|stripe\|deploy\|requests\." services infrastructure` | Wrapper: einziger Netzpfad `urlopen` auf `http://10.0.2.2:11434/api/generate`, einziger Schreibpfad `OUT_DIR/<role>-<run>.md`; keine Treffer fuer Shell/Socket/Mail/Loeschen. Repo: einziger Client `services/adc-core/src/router/client.rs` (Allowlist), sonst nur Beobachtungs-`curl` GET in `rollback-test.sh`. Keine Linear-/Mail-/Cloud-Tools konfiguriert |
| WP6 Stop | `pkill`, SIGINT auf postmaster, `ss -tln`, `pgrep` | Paperclip und Embedded-Postgres gestoppt, keine Ports 3100/13100/54329 offen |

Advisory-Stand im gepinnten Code `c0f13289` (nur Lesen/Code, keine Angriffe): `approvals.ts` setzt `decidedByUserId = req.actor.userId ?? "board"` (GHSA-p7mm); `assertNoAgentHostWorkspaceCommandMutation` in agents/issues/projects/execution-workspaces (GHSA-vr7g, -265w); `assertCompanyAccess` 23x in `agents.ts` (GHSA-47wq, -3xx2); `ui/src/lib/authorizationUrl.ts` blockt `javascript:` (GHSA-fpw4); `releases/v2026.414.0.md`/`v2026.416.0.md` im Baum (GHSA-68qg, Fix-Version 2026.416.0 < Pin). Live: `Host: evil.example.com` -> 403, unauth `GET /api/companies` -> 403 (authenticated). GHSA-x8hx (DNS-Rebinding, 2026-07-22) hat in der GitHub-API keine `patched_versions`: Host-Guard `private-hostname-guard.ts` vorhanden (nur numerischer Host als Direktzugriff, sonst Allowlist), formal aber nicht als geschlossen belegt. Nicht belegt: GHSA-xfqj/-w8hx/-3pw3/-gqqj (nur Code-Lage bzw. keine Logins in der VM).

Risiken/Offenes: [OFFEN] `process`-Adapter laeuft ohne Isolation als VM-User `deb` (sudo/Docker-Gruppe), Spike 1 (Podman/Launcher) nicht Teil WP6; Firefox mit Internet laeuft in der VM, DNS-Rebinding-Empfehlung (kein Browser auf derselben Maschine) bleibt offen, Board-Bedienung nur per curl; Linear-Kommentar entfaellt bis H5; Agenten-Audit nur als Run-Log/Wrapper-Ausgabe (Prompt-SHA-256), nicht in der signierten `adc-core`-Kette. [EMPFEHLUNG] Hakan: Komplett-VM-Snapshot des Overlays `/home/hb/adc-vm.qcow2` nach geordnetem Herunterfahren der VM (`cp --reflink`/`qemu-img convert`) als G5-Vollsicherung; wurde nicht gemacht. `rollback-test.sh restore` verschiebt das alte Home nach `<home>.pre-restore-*` statt zu loeschen (`~/paperclip-wp6-home.pre-restore-*` koennen von Hakan entfernt werden). Eigener Fehlgriff: `db-dump` legte kurz `~/.paperclip` an (Standard-Instanz); Dump nach `~/adc-rollback/stray-default-dump.sql.gz` verschoben, leeres Verzeichnis entfernt, Skript korrigiert.

## WP4 HITL-Inbox in Linear (2026-11-20, VM + Sandbox-Workspace `hakanbalci`/Team `HAK`, nichts committet)

| WP | Befehl | Ergebnis |
|---|---|---|
| WP4 | `cargo test --workspace` | 29 Tests ok (9 audit, 12 `tests/hitl_selfapproval.rs`, 8 router, 1 live ignoriert) |
| WP4 | `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings` | ok |
| WP4 | `cargo deny check` / `cargo audit` | advisories/bans/licenses/sources ok / exit 0 (62 Crates); keine neue Abhaengigkeit |
| WP4 | `python3 -m unittest discover -s services/linear-bridge/tests` (mit `ADC_CORE_BIN`) | 12 Tests ok (7 Gateway/Poll, 5 mit echtem `adc-core`, Wegwerf-Keys) |
| WP4 | `python3 setup_linear.py --dry-run`, danach real, danach nochmal | 5 Status, 26 Labels, 1 Template angelegt (je mit Audit, 64 Eintraege = 32 Objekte x intent+done); 2. Lauf "nothing to do" (idempotent) |
| WP4 | `python3 tests/e2e_linear.py` (Dummy-Issue HAK-5) | Anlage -> Awaiting HITL (hitl:pending) -> Poll zeigt Issue -> `Approved` per `set_status` abgelehnt -> Token mit Agent-Key: `invalid_signature` -> falscher Diff-Hash: `diff_hash_mismatch` -> gueltiges Token (Wegwerf-Key/-Pubkey): `Approved` + `hitl:approved` -> Replay: `replay` -> Poll ohne Anomalie. Linear-Readback: HAK-5 Status Approved |
| WP4 | `adc-core verify` auf E2E-Audit-DB | `OK: 84 entries verified` (64 `linear_setup`, 15 `linear_mutation`, 1 `hitl_submitted`, 1 `hitl_approved`, 3 `hitl_rejected`) |
| WP4 | `gitleaks dir . --redact -c .gitleaks.toml` (VM-Baum) | no leaks |
| WP4 | `ruff check` | NICHT ausgefuehrt: kein ruff in der VM, Download eines ungepinnten Binaers wurde vom Sicherheits-Gate verweigert; Ersatz nur `py_compile` ok. `pytest` ebenfalls nicht installiert (unittest genutzt, Tests sind pytest-kompatibel). `pip-audit`: keine Python-Abhaengigkeiten |

Umfang: `services/adc-core/src/hitl/{mod,token}.rs`, `tests/hitl_selfapproval.rs`, CLI `adc-core {audit-append,pubkey,sign-approval,approve}` (`main.rs`), `services/linear-bridge/{bridge.py,setup_linear.py,pyproject.toml,README.md,tests/}`. Token: Ed25519 (vorhandenes `ed25519-dalek`) ueber laengenpraefixiertes (issue_id, diff_hash, approver, nonce, expires), TTL <= 7 Tage, Nonce einmalig in `hitl_nonce` (Audit-DB, wird vor dem Audit-Eintrag verbraucht). Abgelehnt: ungueltige Signatur, falscher Approver/Issue/Diff-Hash, abgelaufen, Replay, Approver-Key = Dienst-/Agent-Key, Approver = Autor oder `agent:*`. Jede Entscheidung (auch Ablehnung) = signierter Audit-Eintrag `hitl_approved`/`hitl_rejected`.

AK3 belegt (Tests `valid_token_approves_and_is_audited`, `agent_cannot_self_approve_with_own_key`, `wrong_diff_hash_or_issue_is_rejected`, `replay_is_rejected`, `author_equals_approver_is_rejected`, E2E HAK-5). AK8 fuer HITL/Linear belegt: jede Mutation `intent`+`done`/`failed`, Kette verifiziert.

Offen/Annahmen: (1) Wegwerf-Pubkey-Konfiguration im Test; Hakans echte Signatur nicht ausgefuehrt, Befehl in `services/linear-bridge/README.md` (PKCS#8-Format der `.pem` ist Annahme). (2) Dienst-Signierschluessel des Gateways ist in E2E ein Wegwerf-Seed in `~/adc-e2e` (VM); Produktivschluessel/H6 offen. (3) Flache Labels statt Linear-Gruppen (Exklusivitaet [OFFEN] laut research/04); Gateway setzt `hitl:*` exklusiv. (4) Dummy-Issue HAK-5 und 3 Kommentare bleiben im Sandbox-Team (kein Loeschen erlaubt). (5) Reconcile meldet manuelles `Approved` nur per Audit+Kommentar, setzt es nicht zurueck. (6) Linear-Key lag nur in `~/adc-keys/linear.key` (VM, 0600), nach den Tests geloescht. (7) Bridge nutzt Linear-Personal-Key (kein OAuth-App-Token).

## WP7 Ollama-Benchmark-Gate AK7 (2026-11-21, Messung VM -> Host-Ollama, nichts committet)

| WP | Befehl | Ergebnis |
|---|---|---|
| WP7 AK7 | `python3 -I tests/benchmark/ollama_bench.py --out out {ps,vram,tps,ttft,toolcall,classify} qwen3.5:9b / qwen3.5:4b`, `embed bge-m3`, `soak qwen3.5:9b --minutes 60 --interval 6` (VM, `http://10.0.2.2:11434`); Host: `nvidia-smi`-Sampler 1 s + Watchdog (Abbruch > 85 C) | Details/Tabelle `docs/iteration-1/BENCHMARK_ERGEBNIS.md`, Rohdaten `docs/iteration-1/benchmark-raw/`. Bestanden: GPU 100 %, VRAM, Tokens/s, TTFT, Tool-Calling 9b, Klassifizierung 9b, Dauerlast. Verfehlt: Tool-Calling 4b (87,5 %), Klassifizierung 4b (Recall Restricted/Confidential/Secret 85,7 %, 6 Fehlrouting nach unten, alle Restricted -> Confidential) |

Offen: Deutsch-Qualitaet (manuelle Bewertung durch Hakan) nicht Teil dieses Laufs; `gitleaks` auf dem Host nicht vorhanden, Secret-Scan der neuen Dateien nur per Sichtpruefung (Dummy-Werte).
