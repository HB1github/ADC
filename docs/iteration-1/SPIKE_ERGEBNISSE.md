# Spike-Ergebnisse Iteration 1 (ADR-0001 §7, ROADMAP §2.3)

Stand 2026-11-21. Alle Laeufe in der QEMU-VM (`deb@127.0.0.1:2223`, Paperclip `v2026.1117.0` = `c0f13289`, Pin: [`paperclip.pin`](../../infrastructure/vm/paperclip.pin)), Wegwerf-Werte, kein Angriffstest, nichts committet. Weitere Belege: [FORTSCHRITT.md](FORTSCHRITT.md).
Legende: bestanden / teilweise / offen. Nur belegte Ergebnisse.

| Spike | Status |
|---|---|
| 1 Isolation (rootless Podman, Egress-Allowlist) | **offen** (nicht Teil MVP) |
| 2 Broker (voller Tool-Broker) | **offen** (nicht Teil MVP); Teilbeleg HITL-Token (WP4) |
| 3 Paperclip-Rest (`authenticated`, Cross-Tenant, Skill-Import, DNS-Rebinding) | **teilweise**: `authenticated` belegt, Rest offen |
| 4 Ollama-Spike | **bestanden** |
| 5 Export/Rollback | **bestanden** (Grenze: kein Komplett-VM-Snapshot) |
| 6 Telemetrie/Egress | **bestanden** (Grenze: Polling) |
| 7 Lizenz-Rest | **bestanden** mit Auflagen (siehe unten) |

## Spike 1 und 2 (offen, bewusst nicht Teil des MVP)
- Methode: keine. Lueckendokumentation: Der `process`-Adapter laeuft ohne Isolation als VM-User `deb` (sudo, Docker-Gruppe); es gibt keinen Podman-Launcher und keinen Seiteneffekt-Broker. MVP deshalb strikt read-only (AK6).
- Teilbeleg Broker: Linear-Schreibpfad nur ueber Gateway; `Approved` nur mit gueltigem Ed25519-Token, Diff-Hash-gebunden, jede Entscheidung signiert im Audit (FORTSCHRITT WP4, `services/adc-core/tests/hitl_selfapproval.rs`). Das ersetzt Spike 2 nicht.
- Folge (ROADMAP §2.3): ADR-0001 bleibt `proposed`, bis Spike 1 (Q1/2027) laeuft.

## Spike 3: Paperclip-Rest-Tests (teilweise)
- Methode: Konfig-/Laufzeitpruefung der eigenen Instanz, Code-/Changelog-Lesen, kein Rebinding-Aufbau.
- Belegt (`authenticated`): `GET /api/health` -> `deploymentMode=authenticated`, `deploymentExposure=private`, Commit `c0f13289` (Lauf 2026-11-21 00:0x, `~/adc-wp7/pc.log`). `config.json`: `bind=loopback`, `host=127.0.0.1`, `telemetry.enabled=false`. Aus WP6: unauth `GET /api/companies` -> 403, `Host: evil.example.com` -> 403; Sign-in als Board-Dummy-Konto per `/api/auth/sign-in/email` funktioniert, Agent-Hire erzeugt `pending_approval` (Board-Approval noetig).
- Advisories: Fix-Stand per Code/Changelog gelesen (FORTSCHRITT WP6, Absatz "Advisory-Stand"). GHSA-x8hx (DNS-Rebinding) formal nicht als geschlossen belegt.
- **Offen:** echter Cross-Tenant-Test (nur Import in zweite Company, keine Zugriffspruefung mit zweitem Nutzer), Skill-Import-Verhalten, DNS-Rebinding (laut Vorgabe nicht ausgefuehrt), MFA/Passkeys.
- Folge: `local_trusted` wird nicht eingesetzt (Empfehlung `authenticated` bleibt). Bestehen 1-3 nicht vollstaendig -> Exit-Kriterium 1 formal nicht erfuellt; Entscheidung bei Hakan.

## Spike 4: Ollama-Anbindung / Allowlist (bestanden)
- Methode: Agenten `research` (`qwen3.5:9b`) und `qm` (`qwen3.5:4b`) als Paperclip-`process`-Adapter (`infrastructure/vm/adc_ollama_agent.py`) gegen Host-Ollama `10.0.2.2:11434`; Router-Allowlist in `adc-core` exakt dieser Endpoint.
- Befehl (2026-11-21): Paperclip gestartet (`pnpm paperclipai run -d ~/paperclip-wp6-home`, `PAPERCLIP_TELEMETRY_DISABLED=1 DO_NOT_TRACK=1`), Sign-in, `POST /api/agents/{id}/heartbeat/invoke` fuer beide Agenten; Router-Tests `cargo test --test router_confidential` (inkl. Endpoint ausserhalb Allowlist blockiert+auditiert).
- Ergebnis: beide neuen Runs `succeeded`, exit 0 (`430856ab…` qm, `80f9ab31…` research); Router-Tests 8 ok; Live-Test WP5 (generate + embed 1024 Dim.) ok. Kein externer Modellaufruf (Spike 6). Version Host-Ollama `0.40.16`.
- Grenze: Modellqualitaet/Benchmark nicht Teil dieses Spikes (siehe `BENCHMARK_ERGEBNIS.md`, AK7).

## Spike 5: Export/Rollback (bestanden)
- Methode: `infrastructure/vm/rollback-test.sh` auf Kopie der Paperclip-Instanz (92 MB) inkl. `adc-core`-Audit-DB; Manifest-Hash (sha256 ueber alle Dateien); Mutation (Audit-Eintrag, geloeschtes Verzeichnis, Fremddatei); Restore; `adc-core verify`.
- Ablauf/Ergebnis (2026-11-21, `~/adc-wp7/`, Skript `adc-wp7-rb.sh`):
  - vorher: `adc-core verify` -> `OK: 84 entries verified`, audit.db sha256 `25587867…dfbd`; Snapshot-Manifest `bfe0d4b5…a821fda`
  - nach Mutation: 85 Eintraege verifiziert, sha256 `973d6154…`
  - `rollback-test.sh restore` -> `RESTORE PASS manifest=bfe0d4b5…` (identisch); audit.db sha256 wieder `25587867…dfbd`; Fremddatei weg; `verify` -> `OK: 84 entries verified`, exit 0
  - nach Rollback weiter anhaengen: `OK: 85 entries verified`
  - Negativ: manipuliertes Tar -> Restore bricht an der Tar-Pruefsumme ab (rc=1)
- JSON-Export/Re-Import (aus WP6, `~/adc-rollback/export-json/`): companies/agents/issues/approvals/activity + sha256, Portability-Export, Re-Import in neue Company ok; SQL-Dump 266 KB.
- Grenzen: Snapshot ist ein kalter Tar der Instanz, kein Komplett-VM-Snapshot (`/home/hb/adc-vm.qcow2` nicht gesichert; Empfehlung an Hakan, offen). Re-Import setzt Agenten auf `paused`.

## Spike 6: Telemetrie/Egress (bestanden)
- Methode: `infrastructure/vm/egress-check.sh 110 <log>` (ss-Polling 0,2 s) waehrend Paperclip-Start, Sign-in und beider Agenten-Runs; Config + Env: Telemetrie/Update-Check aus; Sentry nur bei gesetzter DSN (`server/src/sentry.ts`, keine DSN gesetzt).
- Ergebnis (2026-11-21): exit 0, 0 `VIOLATION`; einziges externes Ziel eines Scope-Prozesses `10.0.2.2:11434` (ALLOW, python3). Sonst nur `10.0.2.2:67` (DHCP) und Host-Rueckkanal (SSH, INFO). Frueherer Lauf WP6 gleich (0 Verstoesse).
- VM-Haertung: `firefox-esr` (153.7.0esr), `firefox-esr-l10n-de` und verwaiste `libevent-2.1-7t64` per `apt-get remove`, danach `purge firefox-esr` entfernt (`dpkg -l | grep -ci firefox` -> 0; kein `firefox`-Prozess; kein `~/.mozilla`). Damit entfaellt der Browser mit Internet-Egress und das DNS-Rebinding-Risiko "Browser auf derselben Maschine".
- Grenzen: Polling, Verbindungen unter 0,2 s koennen fehlen; kein tcpdump/Firewall-Erzwingung in der VM (Beobachtung, keine Blockade). In der VM lauscht `127.0.0.1:11434` und `127.0.0.1:37837` (nicht von WP7 gestartet, vermutlich Host-Tunnel; Herkunft nicht geprueft).

## Spike 7: Lizenz-Rest (bestanden mit Auflagen)
- Methode: LICENSE-Dateien im gepinnten Paperclip-Baum gelesen; `pnpm licenses list --prod --json` (1054 Pakete); `cargo deny list/check licenses` fuer ADC.
- Teil-Lizenzen (ADR-0001 §7 Nr. 7): `packages/adapters/hermes/LICENSE` MIT (Nous Research), `packages/shared/src/cliplab/LICENSE` MIT (bloub/Cliplab), `ui/public/brands/adapters/LICENSE` MIT (LobeHub), `skills/complain/LICENSE` und `skills/suggestion-box/LICENSE` MIT (Denver Technologies), zusaetzlich `packages/teams-catalog/.../speko-company-phone-agent/LICENSE` MIT. Root `LICENSE` MIT (Paperclip AI). Alle 30 `package.json` mit Lizenzfeld = MIT, die 10 ohne Feld sind `private`. Kein `ee/`- oder `enterprise`-Verzeichnis im Baum (Enterprise-Grenze: keine gefunden; Befund gilt nur fuer diesen Commit).
- Abhaengigkeiten (prod): MIT 823, Apache-2.0 107(+3), ISC 57, BSD-3 28, BSD-2 4, Unlicense 4, MPL-2.0 3 (lightningcss), LGPL-3.0-or-later 2 (`@img/sharp-libvips`, dynamisch gelinkte Binaerbibliothek), EPL-2.0 1 (`elkjs`), `(MIT OR GPL)` 1, Python-2.0 1, "Unknown" 10 und "SEE LICENSE IN LICENSE.md" 1: `@anthropic-ai/claude-agent-sdk*`, `@cursor/sdk*`, `@github/copilot-linux-x64`, `opencode-linux-x64*`, `khroma`.
- Auflage [EMPFEHLUNG]: nur `process`-Adapter einsetzen; die Adapter/SDKs `claude-agent-sdk`, `cursor`, `copilot` (proprietaer/unklar) nicht aktivieren und nicht weitergeben; Paperclip unveraendert nutzen, nicht redistribuieren, bis Hakan/Jurist die MPL-/LGPL-/Unknown-Pakete bewertet hat. Nicht geprueft: Lizenztexte der "Unknown"-Pakete im Einzelnen.
- ADC-Rust (`cargo deny check licenses`): ok (Allowlist MIT, Apache-2.0, BSD, ISC, Unicode-3.0, Zlib, CC0; `memchr` ist `Unlicense OR MIT`, erfuellt ueber MIT). `cargo deny check` gesamt ok.

## Spike 3 Rest (Iteration 2, WP5, 2026-11-21)
Methode: Wegwerf-Instanz (VM `~/adc-wp5/home`, Port 3101, Config aus WP6-Home kopiert, eigene Zufalls-Secrets, nur Loopback, Dummy-Konten `*@wp5.invalid`), nur Konfig-/Zugriffspruefung, keine Angriffs-/Exploit-Tests, kein Rebinding-Aufbau. Instanz danach gestoppt.
- **Cross-Tenant (bestanden fuer Nicht-Mitglied):** Admin A legt Firma X und Y an; Nutzer B (ohne Mitgliedschaft) bekommt `GET /api/companies` = `[]` und fuer `/companies/{X,Y}`, `/agents`, `/members`, `/issues` jeweils 403 "User does not have access to this company"; ohne Session 401/403; `Host: evil.example.com` 403. **Grenze:** Zwei Nutzer mit je einer eigenen Mitgliedschaft (Mitglied X darf Y nicht) nicht getestet, nur Nicht-Mitglied gegen beide Firmen; Code-Review `assertCompanyAccess` (Mitgliedschaftspruefung, Agent-Keys firmengebunden) stuetzt das.
- **Befund Registrierung:** `auth.disableSignUp=false` (Default, auch in der WP6-Instanz): `POST /api/auth/sign-up/email` legt ohne Einladung/E-Mail-Verifikation Konten an (sie haben keine Rechte). Empfehlung: nach Einrichtung `disableSignUp=true` (Config oder `PAPERCLIP_AUTH_DISABLE_SIGN_UP=true`) und Test wiederholen.
- **Befund Bootstrap:** Solange `bootstrapStatus=bootstrap_pending`, kann die erste eingeloggte Session per `POST /api/bootstrap/claim` Instanz-Admin werden (so in dieser Messung). In Produktion Bootstrap vor jeder Erreichbarkeit abschliessen, Sign-up erst danach schliessen; WP6-Instanz: Status vor Betrieb pruefen.
- **MFA/Passkeys:** In `server/src/auth/better-auth.ts` keine 2FA-/Passkey-/TOTP-Konfiguration gefunden (Code-Suche) -> nicht verfuegbar/nicht aktiviert. Luecke fuer Board-Konten; Kompensation: nur Loopback/privat + starkes Passwort + `disableSignUp`.
- **Skill-Import:** Quellen werden per `POST /companies/:id/skill-sources` (Typen u. a. github) angelegt; Richtlinie `company-skill-policy` hat `defaultEffect: "allow"` (Default). Empfehlung: Policy auf `deny` mit expliziter Allowlist (nur geprueftes Repo/Pfad, Version gepinnt) stellen; konkrete Konfiguration und Test (Quelle ausserhalb Allowlist abgelehnt) offen, nicht ausgefuehrt.
- DNS-Rebinding: weiter nur Konfig (`allowedHostnames` leer, Loopback-Bind, Host-Header 403); GHSA-x8hx formal nicht als geschlossen belegt.
Ergebnis: Punkte Cross-Tenant (Nicht-Mitglied), Host-Header, MFA-Status belegt; offen bleiben Zwei-Mitglieder-Test, Skill-Allowlist-Test, Passkeys. Exit-Kriterium 3 bleibt teilweise.

## Spike 3 Haertung (Iteration 3, WP5, 2026-11-21)
Methode: Wegwerf-Instanz (VM `~/adc-wp5/home`, Port 3101, Loopback, Dummy-Konten `*@wp5.invalid`), nur Konfig-/Zugriffspruefung, keine Angriffstests; Instanz danach gestoppt (Port 3101 zu).
- **Zwei-Mitglieder-Test: bestanden.** Admin A legt Firma X und Y an; Nutzer B (Einladung, Mitglied X) und Nutzer C (Einladung, Mitglied Y). B sieht nur X (`GET /companies` = [X]) und bekommt auf Y 403 "User does not have access to this company"; C umgekehrt. Beitritt per Einladungslink wurde ohne separate Admin-Freigabe wirksam (join request war beim `approve` schon nicht mehr pending) - Einladungen sind damit selbst die Freigabe; Einladungen nur gezielt erzeugen.
- **Sign-up schliessen: bestanden.** `auth.disableSignUp=true` (Config) -> `POST /api/auth/sign-up/email` = 400 `EMAIL_PASSWORD_SIGN_UP_DISABLED`; bestehende Nutzer arbeiten weiter. Konten muessen danach per Einladung entstehen. Empfehlung: in der WP6-Instanz setzen (nicht umgesetzt: Instanz laeuft fuer die Plugin-Tests).
- **Skill-Policy: teilweise.** `PUT /companies/:id/skill-policy` mit `defaultEffect=deny` und Allow-Regel (nur `catalog`) wurde angenommen (Revision 1). Evaluierung fuer den Board-Admin liefert trotzdem `allowed: true, reason: legacy_compatibility` (Board-Nutzer mit breiten Rechten bleiben bei Default-Deny erlaubt; die Policy bindet Agenten). **Nicht getestet:** Auswertung mit Agent-Principal (kein Agent in der Wegwerf-Instanz) - "Quelle ausserhalb Allowlist abgelehnt" damit nicht belegt. Fremde Firma: Evaluate 403.
- **MFA/Passkeys:** unveraendert nicht vorhanden (siehe Iteration 2).
Ergebnis: Cross-Tenant mit Mitgliedern bestanden, Sign-up geschlossen bestanden, Skill-Allowlist fuer Agenten offen.

## Spike 3 Produktiv-Haertung (Iteration 4, WP6, 2026-11-21)
- **Sign-up in der produktiven VM-Instanz geschlossen** (Backup der Config in `~/adc-wp5/prod-backup/`): `auth.disableSignUp=true`, Neustart, `POST /api/auth/sign-up/email` = 400 `EMAIL_PASSWORD_SIGN_UP_DISABLED`, Board-Login funktioniert, Bootstrap-Status `ready`, ADC-Plugin `ready`.
- **Skill-Policy mit Agent-Principal getestet: bestanden mit Befund.** Nur `defaultEffect=deny` genuegt NICHT: Agenten tragen die Legacy-Grants `skills:create`/`skills:suggest-changes` und bekommen dadurch `allowed: true, reason: legacy_compatibility`. Mit expliziten Regeln wirkt die Allowlist: Deny-Regel (Prioritaet 100) fuer alle Agenten auf alle `skills.*`-Aktionen bei Quellen `workspace/git/external_package/generated/unknown` plus Allow-Regel nur `skills.install` aus `catalog`: Agent-Evaluate -> `install/catalog` erlaubt (`allow-catalog-install`), `install/git`, `import/git`, `create/workspace`, `install/external_package`, `update/unknown` abgelehnt (`deny-non-catalog`). Policy bleibt in der Instanz aktiv (Firma ADC WP6 Test).
- **MFA:** Entscheidungsvorlage ADR-0026 (Kompensation A: Loopback + SSH-Tunnel + Token-geschuetzte Freigaben).
- **Anker-Automatisierung:** `infrastructure/vm/adc_anchor.sh` (anchor + verify --anchors, crontab-faehig); Test mit Wegwerf-Schluessel OK (2 Anker verifiziert); Erstanker mit Hakans Schluessel und Git-Ablage bleiben H6. Kettenkuerzung wird im Rust-Test `audit_anchor.rs` belegt (die DB ist append-only, ein Loeschen per SQL scheitert).
