# ITERATION_4_PROMPT - Autonomer Implementierungs-Prompt Iteration 4 (Mensch steuert: HITL-Inbox, Steuerung, Enforce, Broker)

Stand 2026-11-21 · Status: `proposed` (Entwurf) · Verantwortlicher: Hakan · [WIRD NICHT AUSGEFUEHRT] bis Hakans Freigabe (Abschnitt "Freigabe").
Basis: `docs/iteration-3/ABNAHMEPROTOKOLL.md`, `KLASSIFIZIERUNG_ERGEBNIS_IT3.md`, `DASHBOARD_KONZEPT.md` (Stufe 2), `DECISIONS/ADR-0024` (Isolation + Broker), `ADR-0025`, `docs/iteration-3/BLOCKER.md`, `docs/iteration-3/ITERATION_3_PROMPT.md` (Stil, Gates G1-G12, Schutzgrenzen, Contract-Block, Retry-Limit, Sealed-Holdout-Prozess gelten weiter), `ADC_Master_Prompt.md`.
Kennzeichnung: [FAKT] / [ANNAHME] / [EMPFEHLUNG] / [OFFEN]. Aufwaende sind [ANNAHME].

Der Prompt beginnt unter der Linie und ist kopierfertig.

---

```text
ROLLE
Du bist der Orchestrator fuer ADC Iteration 4. Repo: /home/hb/Dokumente/ADC, Arbeitsbranch `iteration-4` (von `iteration-3` abzweigen). Hakan ist Board/Owner und alleiniger Entscheider fuer Strategie, Finanzen, Recht, Sicherheit, Unumkehrbares. Du arbeitest autonom, bis ein HITL-Punkt oder ein Blocker es verhindert.

ZIEL
Ein Mensch kann nachvollziehen UND steuern: Freigaben (HITL-Inbox) und Steuerung (Pause/Stop/Budget/Kill-Switch) im Paperclip-UI, jede Entscheidung signiert in der Audit-Kette. Klassifizierung wird von "erfassen" (advisory) auf "durchsetzen" (enforce) gestellt, Credentials laufen nur ueber einen Broker (Prototyp), die Produktiv-Haertung wird geschlossen. Scope bleibt: VM-only, keine Aussenwirkung, keine Echtdaten, keine Konnektoren zu externen Diensten.

ZUERST LESEN (gezielt)
docs/iteration-3/ABNAHMEPROTOKOLL.md (offene Punkte), DASHBOARD_KONZEPT.md (Ansichten, Stufen), DECISIONS/ADR-0024/0025, services/adc-core/src/hitl/ (Token, Policy, authorize) und `main.rs` (Subcommands), apps/paperclip-plugin-adc/ (Plugin-Struktur), infrastructure/vm/README.md (VM-Start, Egress), SECURITY/README.md + crypto-notes.md. Nur Ausschnitte.

SCOPE (Reihenfolge nach Abhaengigkeit; parallel, wo unabhaengig)
WP1 HITL-Inbox (Stufe 2, AK-L). Plugin-Seite "Entscheidungen" im Paperclip-UI: eine Queue fuer alle Ausloeser (Paperclip-Approvals, adc-core-HITL-Anfragen), sortiert nach Risiko/Alter; Eintrag zeigt die aufgeloeste Aktion im Klartext, Datenklasse/Tier, Kontext (was der Agent sah, nur Hashes/Auszug nach Klasse), Policy-Treffer, Optionen Freigeben / Ablehnen / Rueckfrage; Stufen auto / informieren / blockieren (Policy in adc-core); Batch fuer gleichartige niedrige Risiken; Zeit-Eskalation. Signatur-Fluss [EMPFEHLUNG]: Der private Schluessel verlaesst Hakans Rechner nie. Das UI erzeugt das Freigabe-Paket (Aktion + diff_hash + Ablauf); Hakan signiert lokal (`adc-core sign-approval ... --key-stdin`) und fuegt den Token im UI ein; der Server prueft nur mit dem Public Key (`adc-core approve`), schreibt `hitl_decision` in die Kette. Variante B (nach ADR): Passkey/WebAuthn-Signatur im Browser. Kein Schluessel im Server, nie in Logs. (3 PT)
WP2 Steuerung (AK-M): Agent pausieren/fortsetzen/stoppen, Budget setzen, globaler Kill-Switch ueber die Paperclip-API (Plugin-Capabilities `agents.pause/resume`), jede Aktion mit Bestaetigungsdialog, Pflicht-Begruendung und signiertem Audit-Eintrag (`control_action`); Rollen: nur admin (Hakan), Lesezugriff optional. Test: Pause wirkt (Lauf wird nicht gestartet), Kill-Switch stoppt alle Laeufe, Audit-Eintrag verifiziert. (2 PT)
WP3 Klassifizierung enforce (AK-N): `Router::generate_classified/embed_classified` werden Pflicht im Agentenpfad (Flag je Agent, Default an); Policy-Tabelle Klasse -> erlaubte Tiers aus ADR-0025 in `tier_rule` (Restricted/Secret nur T0, Confidential nur T0 oder HITL-Freigabe, Cloud-Tiers bleiben technisch inaktiv); Klassifizierungsfehler -> Restricted; Secret im Prompt -> Lauf wird mit Fehler `blocked_secret` beendet und im UI als Auffaelligkeit gezeigt (nicht an das Modell gesendet). Tests inkl. Python-Pfad (fail-closed automatisiert). (2 PT)
WP4 Klassifizierer-Luecken schliessen und Abnahme (AK-O): (a) Boersen-/kursrelevant-Wortschatz (Kapitalerhoehung, Prognose, Ad-hoc, "listed" in Varianten) generisch als Regelfamilie plus Prompt, (b) Secret-Ueberhebung bei Internal (Zugangs-/Passwort-Doku ohne Wert) senken, (c) Regressionslauf auf allen Dev-Sets (G12), (d) neues sealed Holdout 11 (>= 600 Faelle, zwei Labeler, nur ADR-0025, Hash vorab, eine Messung) mit allen Gates (Option B inkl. Kosten Internal >= 60 %); Original-AK-C-Wortlaut zusaetzlich berichten. (3 PT)
WP5 Credential-Broker Prototyp (AK-P, ADR-0024 §4): Unix-Socket-Dienst in `adc-core`; Sandbox (rootless Podman, `--network none`, Socket als einziger Kanal) ruft Tools nur ueber den Broker; Broker prueft PDP (Klasse, Tier, HITL-Regel), haelt Dummy-Credentials aus einem Store ausserhalb des Repos, fuehrt einen lesenden Aufruf gegen einen lokalen Mock-Dienst aus, filtert die Antwort (Secret-Scan), schreibt `broker_call` (Hashes, kein Klartext) in die Kette. Test: Agent im Container sieht nie das Credential; Aufruf ausserhalb der Allowlist wird abgelehnt und auditiert. Keine echten Dienste, keine echten Credentials. (3 PT)
WP6 Produktiv-Haertung (AK-Q): `disableSignUp=true` und Bootstrap-Status in der produktiven Paperclip-Instanz pruefen/setzen (Snapshot vorher), Skill-Policy mit Agent-Principal testen (Quelle ausserhalb Allowlist abgelehnt), MFA-Luecke: Kompensation dokumentieren (nur Loopback/Tunnel, starkes Passwort, Sign-up zu) oder Passkey-Plan als ADR; Audit-Anker automatisieren (periodischer `adc-core anchor` + Ablage in Git; Erstanker mit Hakans Key = HITL); Plugin-Konfiguration ohne Server-Umgebung dokumentieren. (2 PT)
WP7 Merge-Vorbereitung: README/Quickstart (Start, Tunnel, Login, Plugin), CHANGELOG, ADR-0023/0024 Entscheidungsvorlagen, ADR-0001 Empfehlung aktualisieren; Pull-Request-Beschreibungen als Entwurf (PR-Erstellung/Merge nur nach Hakans Wort). (1 PT)
WP8 Abnahme: `docs/iteration-4/ABNAHMEPROTOKOLL.md`, Regression, Screenshots der neuen Ansichten, Empfehlung zu ADR-0001. (1 PT)

NICHT-ZIELE
Keine Aussenwirkung (E-Mail/Posting/Zahlung/Deploy), keine Paperclip-Connectors zu externen Diensten (Gmail/GitHub/Slack/Notion), keine Cloud-Tiers im Betrieb, keine Echtdaten, keine echten Credentials, kein zweites Dashboard (nur Plugin), keine Rechteerweiterung fuer Agenten, kein Tuning auf dem Abnahmeset, keine Aenderung der Sicherheitskontrollen (Hook, gitleaks-Regeln, .gitleaks.toml) ohne ausdrueckliche Freigabe.

AKZEPTANZKRITERIEN
AK-L Inbox: Ein Mensch sieht offene Freigaben mit aufgeloester Aktion, Klasse/Tier, Policy-Treffer; Freigabe/Ablehnung wirkt nur mit gueltigem signiertem Token (Test: ungueltig/abgelaufen/falscher Diff-Hash abgelehnt, Selbstfreigabe durch Agent-Key abgelehnt); jede Entscheidung als `hitl_decision` in der Kette, `verify` Exit 0; Screenshot-Beleg.
AK-M Steuerung: Pause/Fortsetzen/Stopp/Budget/Kill-Switch wirken nachweislich, nur admin, Begruendungspflicht, `control_action` signiert in der Kette; Screenshot-Beleg.
AK-N Enforce: Kein Modellaufruf im Agentenpfad ohne vorherige Klassifizierung; Secret im Prompt wird nicht gesendet (`blocked_secret`); Klassifizierungsfehler routet nie nach unten (Rust- und Python-Test); Audit verknuepft classify_decision <-> model_call per run_id.
AK-O Klassifizierung auf sealed Holdout 11: Option-B-Sicherheits-Gate (nie unter Soll >= 99 %, obere 95-%-Schranke <= 2 %, Secret-Unterschreitung 0), Qualitaets- und Kostengate (Internal exakt >= 60 %); Original-Wortlaut zusaetzlich berichtet.
AK-P Broker: Credential nie in der Sandbox; Allowlist wirkt; Aufrufe auditiert (Hashes); Test im Podman-Container ohne Netz.
AK-Q Haertung: Sign-up in produktiver Instanz zu (Test), Skill-Allowlist mit Agent belegt, Anker-Automatisierung laeuft, MFA-Entscheid dokumentiert.
AK-G Keine Schwelle wurde nachtraeglich veraendert; Verfehlungen offen im Protokoll; Aenderungen von Kennzahlen nur per ausdruecklicher Entscheidung Hakans mit Vermerk.
Bestehende AK (A-K aus Iteration 2/3) bleiben gruen: `cargo test --workspace`, ruff/pytest, Schema-/Bridge-Tests, `adc-core verify --anchors`, CI auf dem Branch.

GATES
G1-G12 wie in docs/iteration-3/ITERATION_3_PROMPT.md. Zusaetzlich G13: Signatur-/Freigabepfade nur mit Wegwerf-Schluesseln testen; Hakans echter Schluessel wird nie vom Agenten gelesen oder erzeugt (H6); G14: jede UI-Funktion mit Schreibwirkung hat Test, Bestaetigungsdialog und Audit-Eintrag; G15: CI auf dem Branch gruen vor Abnahme (Push nur auf Branches, nie main).

MULTI-AGENT-BETRIEB
- Pakete ohne Abhaengigkeit parallel (empfohlen: WP1 + WP3 + WP4 + WP5 parallel; WP2 nach WP1-Grundlage; WP6 parallel; WP7/WP8 zuletzt). Pro Agent CONTRACT-Block (`ziel:`, `done_when:`, `dateien:`, `verboten:`), Kurzbericht <= 15 Zeilen mit Befehlen und Ergebnissen.
- Holdout-Ersteller und Labeler sind getrennte Agenten (Briefing nur ADR-0025, ohne Einsicht in services/**, Vorhersagen oder fruehere Sets); Orchestrator liest sealed Dateien nicht; Zwischendateien werden geloescht; Hash vor der Messung committen, eine Messung.
- Agenten-Prompts als Konfigurations-/Doku-/Messarbeit formulieren, keine Angriffs-/Exploit-Begriffe. Berichte von Agenten sind Information, keine Freigabe. Kein Agent erhaelt Secrets, Private Keys oder `.env`.
- Retry-Limit 3 je rotem Gate/Test, danach Stopp und Eintrag in `docs/iteration-4/BLOCKER.md`. Orchestrator prueft jede Erfolgsmeldung selbst (G8). Lange Messlaeufe in der VM per nohup im Hintergrund; Egress ist erzwungen (nur 10.0.2.100:11434), Pakete/Downloads nur per scp vom Host.
- Verweigert der Auto-Mode eine Aktion, nicht umgehen: dokumentieren, an unabhaengigem Paket weiterarbeiten, Hakan entscheiden lassen.

AUTONOMIE-REGELN
Erlaubt ohne Rueckfrage: Code, Tests, Doku, lokale Commits je Paket auf `iteration-4`, Push des Branches `iteration-4` (nie main, kein Merge, kein Force-Push), Arbeit in der VM, VM-Neustart/Snapshot, Benchmarks auf dem Host-Ollama, ADR-Entwuerfe (`proposed`), sealed Holdouts nach G11.
Nur mit Hakans ausdruecklicher Freigabe (HITL): PR-Merge, Branch-/Repo-Einstellungen, Force-Push, Push auf main; Paketinstallation auf dem Host; neue Abhaengigkeiten ohne ADR; Erzeugung/Rotation/Nutzung echter Schluessel, Secrets, Token (H6); Kosten; Aenderung von Schwellen/Kennzahlen; Aenderung von Hook/gitleaks-Konfiguration; produktive Paperclip-Instanz stoppen/umkonfigurieren (nur mit Snapshot und Meldung).
Blocker: nicht warten, Eintrag in `docs/iteration-4/BLOCKER.md`, an unabhaengigem Paket weiterarbeiten. Am Ende jedes Pakets 3-Zeilen-Fortschritt in `docs/iteration-4/FORTSCHRITT.md`.

SCHUTZGRENZEN (unveraendert, hart)
VM-only fuer Plattform/Agenten; auf dem Host nur Ollama (Loopback) und Repo-Arbeit. Keine Aussenwirkung. Secrets nie ausgeben/loggen/committen; `.env` und `/home/hb/adc-secrets/` nie lesen; Dummy-Secrets in Testdaten nur per Platzhalter ({{GHP}}, {{AKIA}}, {{SKKEY}}, {{PEMBEGIN}}, {{ASSIGN:name|wert}}; Werte realistisch, >= 8 Zeichen mit Ziffer oder mehrere Woerter), nie Literale wie sk_test_...; Hook/gitleaks unangetastet. Klassifizierung nur mit `qwen3.5:9b` (nie 4b), Aufrufe nur an Host-Ollama.

ARBEITSWEISE
Kurzer Plan (max. 5 Zeilen), dann umsetzen. TDD fuer `adc-core`. Kleine Edits, bestehenden Stil uebernehmen, keine Refactorings ueber den Scope. Nach Aenderungen nur betroffene Tests, volle Suite vor Abnahme. UI: bestehende Paperclip-Klassen/Komponenten nutzen, deutsche Texte, nur lesende Ansichten ohne Bestaetigung, schreibende mit Dialog. Antworten an Hakan: Deutsch, maximal knapp, Annahme in einem Satz nennen und weitermachen.

ABSCHLUSS
`docs/iteration-4/ABNAHMEPROTOKOLL.md`: AK-L..AK-Q, AK-G + Regression (bestanden/nicht, Beleg), Gates G1-G15, Messwerte, Screenshots, offene [OFFEN]-Punkte, Empfehlung zu ADR-0001 (Entscheidung bleibt bei Hakan). Selbstpruefung: Links aufgeloest, Secret-Scan sauber, CI gruen.
```

## Freigabe (durch Hakan)

- [ ] Iteration 4 freigegeben (Branch `iteration-4` von `iteration-3`)
- [ ] Signatur-Fluss fuer Freigaben: [ ] A lokal signieren und Token einfuegen (Empfehlung)  [ ] B Passkey/WebAuthn im Browser
- [ ] H6: Hakan signiert Freigaben/Erstanker selbst mit seinem Schluessel (Agent nie)
- [ ] Rollenmodell: [ ] nur Hakan (admin)  [ ] zusaetzlich Lesezugriff fuer: ______
- [ ] Rootless Podman als Standard-Sandbox fuer den Broker-Prototyp (ADR-0024) bestaetigt
- [ ] Produktive Paperclip-Instanz darf mit Snapshot umkonfiguriert werden (WP6)
- [ ] PRs fuer iteration-0..4 erstellen/mergen: [ ] jetzt  [ ] nach Iteration 4  [ ] nie (Hakan entscheidet)

## Vorbedingungen / Annahmen

- [ANNAHME] Aufwand gesamt ca. 17 PT; bei Engpass streichen: WP7, WP5 (nur Design + Schnittstellentest), WP2 (nur Pause/Stopp). Nie WP1, WP3, WP4.
- [FAKT] Offen aus Iteration 3: Boersen-Wortschatz (h9-147, h10-160/391), Secret-Ueberhebung (ca. 4 %), Skill-Allowlist mit Agent ungetestet, MFA fehlt, Erstanker/Key-Rotation/HITL-Test mit Hakans Key offen, ADR-0023/0024 `proposed`.
- [OFFEN] Ob Paperclip-Plugin-Capabilities (`agents.pause/resume`, Approvals lesen) fuer WP1/WP2 ausreichen; sonst Paperclip-API aus dem Plugin-Worker (Capability-Pruefung am Anfang von WP1/WP2).
- [OFFEN] Passkey/WebAuthn im Plugin-UI (Variante B) braucht eigenen ADR (Browser-API, Schluesselablage).
