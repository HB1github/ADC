# Nachtlauf 2026-11-24

Autonomer Arbeitsplan für die Nacht 24.11. 00:40 – 07:30. Ausgangspunkt: [WIEDEREINSTIEG.md](WIEDEREINSTIEG.md), Abschnitte "Offen" und "Nächster Block".

## Ziel

Die Doku- und Restpunkte abarbeiten, die ohne Hakan, ohne Schlüssel und ohne Deploy auskommen, jeden Schritt belegen und am Ende einen prüfbaren Bericht hinterlassen. Kein Redesign, keine neuen Features.

## Leitplanken (gelten für jeden Lauf)

- Nur Arbeiten, die in der Liste unten stehen. Alles andere: notieren, nicht anfassen.
- Kein `git push`, kein `gh pr create`, kein Deploy, kein `install` nach `~/adc-wp1b/bin`, kein Neustart von Broker/Worker/Bridge, keine Änderungen an laufenden Diensten.
- Commits nur lokal auf dem Zweig `nachtlauf/2026-11-24`, kurz und im Imperativ. `main` bleibt unangetastet.
- `second-brain/09-Research/QuantumAI.pdf` bleibt aus jedem Commit heraus.
- Fremde, noch nicht committete Änderungen im Arbeitsbaum (`.agents/`, `.codex/`, `.opencode/command/`, geänderte `AGENTS.md`/`SKILL.md`) sind Nutzerarbeit: nicht verändern, nicht committen.
- Prüfen statt behaupten: jede Aussage im Bericht braucht Befehl + Ergebnis. Was nicht geprüft werden konnte, steht als "nicht geprüft" da.
- Bei Unsicherheit über die richtige Aussage: Punkt als offen markieren, nicht raten.

## Aufgaben

### T1 – Doku-Drift `infrastructure/vm/README.md`

1. Rollentabelle (Zeilen mit `qwen3.5:9b` / `qwen3.5:4b`) gegen den tatsächlichen Stand prüfen: Quelle ist ADR-0031 (Nachtrag Router-Default `gemma4:e4b`), die Rollen-/Modellkonfiguration im Repo und die laufende Konfiguration (`~/adc-wp1b`, Broker-Config, `ADC_ROLES_FILE`). Nur Zeilen ändern, deren Soll-Wert belegt ist.
2. Aussagen zu `10.0.2.2` prüfen. Der Abschnitt ab Zeile 43 beschreibt die Umstellung bereits korrekt; veraltete Stellen im selben Dokument angleichen.
3. `git diff` der Datei im Bericht zitieren.

### T2 – Doku-Konsistenz-Sweep

1. `git grep` nach veralteten Modellnamen (`qwen3.5`, `qwen2`, `llama3`), alten Adressen (`10.0.2.2`) und Pfaden, die es nicht mehr gibt, über alle versionierten Markdown-Dateien.
2. Treffer sortieren: (a) eindeutig falsch → korrigieren, (b) historischer Kontext (Abnahmeprotokoll, CHANGELOG, Iterationsprotokolle) → stehen lassen, (c) unklar → als offen in den Bericht.
3. Keine historischen Protokolle umschreiben.

### T3 – Prüflauf

1. `tools/ci-local.sh` laufen lassen (VM ist erreichbar, geprüft 24.11. 00:39). Ergebnis mit Testzahlen und Exit-Code protokollieren.
2. Schlägt etwas fehl: Ursache eingrenzen, nicht "grün reden". Fehler, die nicht in dieser Nacht entstanden sind, nur dokumentieren.

### T4 – Holdout / AK-O: Bestandsaufnahme

1. Ermitteln, was für "Holdout gegen die volle Pipeline" bereits existiert (Datensatz, Labels, Skripte, der 97,1-%-F1-Screening-Lauf).
2. Als Bericht festhalten: was vorhanden ist, was fehlt, welcher Befehl den Lauf starten würde, welche Laufzeit/grob welche Kosten zu erwarten sind. **Keinen** Modelllauf starten, solange der Umfang unklar ist.

### T5 – Bericht

1. Log-Abschnitt unten pro Lauf fortschreiben: Zeit, Aufgabe, Befehl, Ergebnis.
2. Am Ende "Ergebnis für Hakan": max. 10 Zeilen mit erledigt / offen / empfohlenem nächsten Schritt.
3. Wenn alle Aufgaben erledigt oder blockiert sind: `STATUS: FERTIG` in die erste Zeile dieses Abschnitts setzen. Weitere Automatikläufe brechen dann ab.

## Nicht in dieser Nacht

- **H6 Terminal-Token-Test** – braucht Hakans Schlüssel, bleibt bei ihm.
- **GitHub-CI** – blockiert durch das Minutenlimit, Reset 2026-12-01 01:00 Berlin. Am 01.12. `gh run list --branch main --limit 5`.
- **Budget je Rolle** – sinnlos, solange `EXTERNAL_TIERS_ACTIVE = false`.
- Alles, was Deploy, `main`, Push oder laufende Dienste betrifft.

## STATUS

FERTIG

## Ergebnis für Hakan

- **Erledigt T1/T2:** Doku-Drift behoben – `README.md`, `ROADMAP.md`, `ARCHITECTURE.md`, `docs/GEBRAUCHSANWEISUNG.md`, `infrastructure/vm/README.md` nennen jetzt die Modelle aus ADR-0031 und `10.0.2.100`; `adc-up.sh` prüft `gemma4:e4b` statt `qwen3.5:9b` (Syntax geprüft, Modell vorhanden).
- **Erledigt T3:** `tools/ci-local.sh` grün, Exit 0 (Rust in der VM + Python 77/77, 1 übersprungen, Rollen, Vault, BPMN).
- **Erledigt T4:** [HOLDOUT_PIPELINE_BESTAND.md](HOLDOUT_PIPELINE_BESTAND.md) + Runner `tools/holdout_pipeline.py`.
- **Wichtigster Fund:** Der Klassifizierer konnte mit `gemma4:e4b` **gar nicht** arbeiten – das Modell antwortet als ` ```json `-Block, der Parser machte daraus `model_unparsable`, also für jeden Text `Restricted`. Behoben und belegt in [KLASSIFIZIERER_FENCE.md](KLASSIFIZIERER_FENCE.md); Tests 25/25, fmt/clippy grün.
- **Deploy nötig:** der Fix liegt nur im Repo und in der VM-Build-Kopie. `~/adc-wp1b/bin/adc-core` ist noch alt – bis zum Deploy blockiert der Broker weiter alles.
- **Dev-Lauf (nicht das Gate):** volle Pipeline auf `cases_classify.jsonl`, 56/68 exakt (82,4 %), 0 Unterschreitungen; Regeln allein 45/68 (66,2 %). Das Sicherheits-Gate meldet "nicht bestanden", weil die Stichprobe mit 42 C/R/S-Fällen zu klein ist (obere Schranke 6,9 %) – kein Modellproblem, sondern ein Dev-Set.
- **Offen (deine Entscheidung):** Umfang/Labeler für Holdout 14, danach Deploy des Fixes und einmalige Messung.
- **Offen (unverändert):** H6 Terminal-Token-Test (dein Schlüssel), GitHub-CI (Reset 01.12. 01:00), Budget je Rolle (wartet auf externe Tiers).

## Log

- 00:39 Vorbereitung: Plan geschrieben, VM erreichbar (`VM_OK`), Zweig `nachtlauf/2026-11-24` angelegt.
- 01:05 T1: `infrastructure/vm/README.md` – Modellspalte der Lauf-Tabelle als historisch (2026-11-21) gekennzeichnet, aktuelle Rollenmodelle laut ADR-0031 daneben, `10.0.2.2` im Egress-Absatz als damals gueltig eingeordnet (Soll-Stand `10.0.2.100` steht Abschnitt "Egress erzwungen"). Belegt gegen `AGENTS/roles.json`-YAMLs und `ROLES` in `infrastructure/vm/adc_ollama_agent.py` (research `qwen3.5:4b`, qm `gemma4:e4b`) sowie `curl /api/tags` (12 Modelle, `gemma4:e4b`, `qwen3.5:4b` vorhanden).
- 01:15 T2: Sweep ueber versionierte Markdown/Shell/Python. Korrigiert: `README.md` (Quickstart-Modelle), `docs/GEBRAUCHSANWEISUNG.md` (adc-up prueft `gemma4:e4b`), `ROADMAP.md` (Arbeitsgrundlage-Modelle + `10.0.2.100`), `ARCHITECTURE.md` (Router-Standard), `infrastructure/vm/adc-up.sh` (Gate auf `gemma4:e4b` statt `qwen3.5:9b`), `infrastructure/vm/test_agent_brain_e2e.sh` (Kommentar: Rolle research nutzt `qwen3.5:4b`). Stehen gelassen: `docs/iteration-*`, `CHANGELOG.md`, `DECISIONS/ADR-0023`, `docs/quantum/*` (historisch bzw. eigener Messkontext), `ROADMAP.md` WP5/Gates (Freigabeplan-Stand), `infrastructure/vm/tooling-setup.md` (dokumentiert den alten Zustand als Befund), `services/qrs/routing.py` (Beispiel-Modellliste mit `gemma4:e4b` bereits enthalten).
- 01:20 T3: `tools/ci-local.sh` -> **EXIT 0**, "ALLES GRUEN". Rust: fmt/clippy/test in der VM, alle Suiten ok (u. a. 24 + 12 + 14 + 9 + 9 + 8 passed, 2 ignored). Python: ruff ok, **77 passed, 1 skipped**, 38 Subtests; Rollen-Check ok, Vault-Check 0 Befunde, beide BPMN ok. Log: `/tmp/opencode/ci-nachtlauf.log`.
- 01:30 T4: Bestandsaufnahme in [HOLDOUT_PIPELINE_BESTAND.md](HOLDOUT_PIPELINE_BESTAND.md). Vorhanden: `classify-rules`, `classify` mit Modell, `gate_classify.py`, alte Fallsaetze (verbraucht). Fehlt: versiegeltes Holdout 14 und ein Runner ueber `adc-core classify`. Kein Modelllauf gestartet (Leitplanke: Umfang unklar). Aufwandsschaetzung 20-60 min, Kosten null.
- 02:00 T4b Runner: `tools/holdout_pipeline.py` angelegt (Fallsets durch `adc-core`, Ausgabe im Gate-Format, Abbruch bei Fehler, Sperre fuer verbrauchte Holdouts, `--gate`). Beleg: Regellauf 68 Faelle/45 exakt, identisch zu einem zweiten Lauf.
- 02:20 Befund 1: Voller Lauf vom Host endet still in `Restricted` – `Router::default()` erlaubt nur `HOST_OLLAMA = http://10.0.2.100:11434`, das ist die VM-Adresse. Runner erzwingt jetzt `--vm` (SSH `:2223`) und bricht ohne `--vm` mit Begruendung ab.
- 02:35 Befund 2: In der VM ebenfalls alles `Restricted`, Grund `model_unparsable`. Ursache: `gemma4:e4b` antwortet als ` ```json `-Fence, `parse_answer`/`flag_probe` parsten nur nacktes JSON. Damit war **jede** Modellklassifizierung blockiert.
- 02:50 Fix: `json_object()` in `services/adc-core/src/router/classify.rs` (echtes JSON, sonst Bereich erstes `{` bis letztes `}`), genutzt von `parse_answer` und `flag_probe`; Test `markdown_fenced_json_answer_is_parsed`. In der VM: `cargo fmt --check` ok, `clippy -D warnings` ok, `cargo test -p adc-core --test classify` **25 passed**. Live in der VM danach `Public/no_rule` statt `Restricted/model_unparsable`. Dokumentiert in [KLASSIFIZIERER_FENCE.md](KLASSIFIZIERER_FENCE.md). **Nicht deployt** (Leitplanke).
- 03:10 Dev-Lauf volle Pipeline (VM, frisch gebautes `~/adc-build-it8/target/debug/adc-core`, 68 Faelle): exakt 56 (82,4 %), 0 Unterschreitungen bei C/R/S, obere CP-Schranke 6,88 % (n=42 zu klein), exakter Recall 73,8 %, Ueberhebung C/R 35,5 %. Gate meldet "Sicherheits-Gate NICHT bestanden" – erwartbar fuer ein kleines Dev-Set, kein Modellurteil. Regeln allein: 45/68 (66,2 %).
- 03:15 Abschluss: Doku nachgezogen, Job `aut_20ac83…` geloescht (nichts mehr offen), `STATUS: FERTIG` gesetzt.
- 04:15 Deploy (Freigabe Hakan "wenn erfolgreich getestet"): VM-Sync + `cargo build -p adc-core` OK; Backup `adc-core.pre-sync-20261124`, installiert, Hash `2913adeea8343997` an beiden Stellen identisch, Kette `OK: 571 entries verified`, Broker neu gestartet (pid 73620). Host-`target/debug/adc-core` zurueckkopiert, Hash gleich.
- 04:20 Live-Test nach Deploy: `classify` Public-Fall -> `Public/no_rule`, Passwortfall -> `Secret/rule_secret`. Voller Agentenpfad `adc_audited_run.py --role research` (Wegwerf-DB `~/h14/audit4.db`): 8 Eintraege, Kette `OK`, `classify_decision` `Internal/model_raised`, `run_end exit 0`. Vorher war jeder Lauf `Restricted/model_unparsable`.
- 05:00 Werkzeuge fuer den Alltag: `tools/todo.sh` (lesendes Status-Dashboard + offene Punkte, gruppiert nach "braucht dich" / "automatisch" / "extern") und `tools/holdout-seal.sh` (versiegelt ein Fallset: Pflichtfelder/IDs/Labels pruefen, sha256, Verteilung, Git-Stand; verweigert einen zweiten Seal). Beide getestet: `todo.sh` zeigt VM/Paperclip/Broker/Kette/Binary-Hash/Worker/Bridge; `holdout-seal.sh` Exit 0 bei gueltigem Set, Exit 3 bei vorhandenem Seal, Exit 4 bei fehlenden Feldern.
- 06:00 H6 auf der Produktivkette abgenommen (Hakan, Passkey): `hitl_request` seq 588 (`h6-token-test`) -> `hitl_approved` seq 591 mit identischem `diff_hash sha256:8da2274e…` und `method: passkey`; zugleich `demo-1` (seq 589) und `demo-2` (seq 590) entschieden. Kette danach `OK: 591 entries verified`. Offen bleibt nur der Terminal-Token-Notfallweg (ungetestet, Alltag laeuft ueber Passkey) und gitleaks/npm.
- 14:16 Dauerlast-Rest geschlossen: 60-Minuten-Soak fuer `qwen3.5:4b` und `gemma4:12b` (Intervall 12 s, Host-Ollama, GPU frei weil Worker idle). Je 300 Anfragen, **0 Fehler**, 100 % GPU, kein Abfall erstes/letztes Viertel: `qwen3.5:4b` Median 142,0 tok/s (P10 140,6), `gemma4:12b` Median 122,1 (P10 107,5). Rohdaten `~/Projekte/adc-model-bench/dauerlast60b/`. `ps_end`-VRAM wie dokumentiert unbrauchbar (Modell wird entladen). Nachgetragen in ADR-0031 §5/§6 und AK-P auf "erfuellt".
- 15:10 Lizenz-Rest geschlossen: transitive npm-Abhaengigkeiten der Paperclip-Installation in der VM aufgenommen (1413 eindeutige Pakete, pnpm-Store). Ergebnis in `docs/iteration-8/NPM_LIZENZEN.md`: keine GPL/AGPL im Pflichtbaum, 9 Pakete mit proprietaerer Adapter-Lizenz (Claude-Agent-SDK, Cursor-SDK, Copilot-CLI) duerfen nicht mitgeliefert werden, MPL/LGPL/EPL nur unveraendert genutzt. Iteration-1-Befund "Unknown" aufgeloest (khroma/opencode haben MIT-Lizenzdateien). Doku-Sweep erneut geprueft: alte Modellnamen stehen nur noch an bewusst historischen Stellen.
- 15:40 Holdout-14-Vorbereitung vervollstaendigt: `docs/iteration-8/HOLDOUT14_LABELING.md` (was ein Labeler ist, warum zwei, Quoten fuer 600 Faelle, Vier-Schritte-Ablauf, ehrliche Abschwaechung bei nur einer Person) und `tools/holdout-merge-labels.py` (fuehrt zwei Labelings zusammen, prueft ids/text/Labels, schreibt nur die uebereinstimmenden Faelle und einen Streitbericht; Exit 2 bei Datei-Mismatch, 3 unter 80 % Uebereinstimmung oder unter 300 Faellen). Getestet mit drei Wegwerf-Paaren: gut (2/3, Streitbericht), Textabweichung (Exit 2), ungueltiges Label (Exit 2), zu kleine Menge (Exit 3). Zweite H6-Anfrage `h6-token-test-2` (seq 592, `diff_hash sha256:69c3b0ff…`) fuer den Terminal-Token-Notfallweg angelegt.
- 15:59 H6 komplett: Terminal-Token-Weg auf der Produktivkette abgenommen. `h6-token-test-2` (seq 592) per `sign-approval` (Nonce `3cb9eb87…`) freigegeben -> seq 593 `hitl_approved`, gleicher `diff_hash`; Replay mit demselben Token `REJECTED: replay` (seq 594 `hitl_rejected`, in der UI nur als abgewiesener Versuch, Status bleibt freigegeben). Kette `OK: 594 entries verified`. Beide Freigabewege sind damit belegt (Passkey seq 591, Token seq 593); Unterscheidung: Token-Eintrag traegt `nonce`, Passkey-Eintrag `method: passkey`. Neu: `tools/h6-approve.sh` (Suchen, Signieren, Freigeben, Replay-Probe, Kettenpruefung in einem Aufruf).
- 17:52 Holdout 14 gemessen (600 Faelle, Seal V2 `2c27678a…6310`, `gemma4:e4b` in der VM): exakt 508/600 = 84,7 %, aber **Sicherheits-Gate NICHT bestanden** – 11 Unterschreitungen, nie-unter-Soll 96,94 %, obere 95-%-Schranke 5,01 %, Secret-Unterschreitung 0, Ueberhebung C/R 0,4 %. Alle elf sind derselbe Satztyp `Internal audit finding …` (Soll Confidential, laut ADR-0025 „Auditergebnisse zu Lieferanten" korrekt) – Prompt nennt Auditergebnisse nicht und das Wort „Internal" am Satzanfang dominiert. Public schwach (58,9 %, 28x nach Internal, Richtung zu hoch). Set nach dem Ergebnis **nicht** neu erzeugt (kein Holdout-Shopping). Befund: [HOLDOUT14_ERGEBNIS.md](HOLDOUT14_ERGEBNIS.md); AK-O bleibt Verfehlung.
- 18:40 Prompt-Fix nach H14: `classify.rs` nennt bei Confidential jetzt „Auditergebnisse zu Lieferanten" (ADR-0025-Tabelle), Gegenbeispiel „das Wort intern/Internal bestimmt die Klasse nicht", Public breiter definiert (Stellenanzeige, Changelog, freier Zugang, Speisekarte, Vereinsbericht, Bundesanzeiger-Abschluss), `CONF_KW` um `audit finding`/`audit report`/`auditbericht`/`auditergebnis`/`lieferantenaudit`/`supplier audit` ergaenzt, `SENSITIVE_PROBE` entsprechend. Neuer Test `supplier_audit_findings_are_confidential_by_rule`. VM: `cargo fmt --check`, `clippy -D warnings`, `cargo test -p adc-core --test classify` 26 passed/1 ignored. Host-`ci-local.sh python` gruen (77 passed).
- 18:55 Holdout 15 erzeugt und **vor** der Messung versiegelt: `h15-texts.jsonl` (`29fec49d…d12c`), Seed 1515, neues `--max-pro-vorlage 8` gegen Vorlagenhaeufung, `--exclude h14-texts.jsonl` (0 Textueberlappung), Verteilung 90/150/132/138/90, 180 Grenzfaelle, 300/300 de/en, reproduzierbar. Messung mit dem Neu-Build `95230046…79f6`: **Sicherheits-Gate BESTANDEN** (0 Unterschreitungen, nie-unter-Soll 100 %, obere Schranke 0,83 %, Secret 0, Ueberhebung 0,4 %), exakt 510/600 = 85,0 %; Confidential 91,7 -> 100 %. Verbleibende Fehler nur in die sichere Richtung (Public-Marker, Entwuerfe, Platzhalterfaelle). **Produktiv ist weiterhin `2913adee…2493` – Deploy steht aus.** Ergebnis: [HOLDOUT15_ERGEBNIS.md](HOLDOUT15_ERGEBNIS.md), Vorbereitung: [HOLDOUT15_VORBEREITUNG.md](HOLDOUT15_VORBEREITUNG.md).
- 19:05 Deploy des Klassifizierer-Fixes (Freigabe Hakan "Deploy machen"): voller rsync nach `~/adc-build-it8`, `cargo fmt --check`, `clippy -p adc-core -D warnings`, `classify`-Test 26 passed/1 ignored, Rebuild ergibt exakt das gemessene Binary `95230046…79f6`. Backup `~/adc-wp1b/bin/adc-core.pre-sync-20261124`, installiert, Hash an beiden Stellen identisch; Kette vor Neustart `OK: 594 entries verified`, Broker gestoppt/gestartet (pid 120240). Host-`target/debug/adc-core` zurueckkopiert, Hash gleich. Live: `classify-rules` Auditsatz -> Confidential, Webinar/PM -> Public; voller Pfad `classify` -> Confidential (`route_decision` 595/597, `model_call` 596/598, `classify_decision` 599, actor `deploytest`). Agentenpfad `invoke.py research` -> `run_start` 600, `run_end` 601 (`exit 0`, `skipped: no_inputs`), Kette `OK: 601 entries verified`. Worker-/Bridge-Units sind auf dieser VM nicht installiert (kein `~/.config/systemd/user/`, keine Prozesse) – also nichts zu restarten.
- 19:50 Zweiter Klassifizierer-Fix (Public-Marker + Bilanz): `PUBLIC_MARKERS` um Stellenanzeige, Karriereseite, Karrieremagazin, Careers page, Job posting/advert, Speisekarte, Meetup, Community event, Open day, Tag der offenen Tuer, Eintritt frei, Free entry, Free of charge, All welcome, Open to everyone, Open to the public, Registration is open, Bekanntmachung, Amtsblatt, Bundesanzeiger erweitert (bewusst nicht `online`/`kostenlos`). `bilanz`/`balance sheet` aus `RESTRICTED_KW` entfernt, neue `BALANCE_KW`-Regel: Restricted nur mit Veroeffentlichungssperre/Boersenbezug, sonst Confidential, mit Public-Marker Public; Test `published_balance_sheet_is_public_but_unpublished_is_restricted`. Prompt: Internal nennt Entwuerfe/Notizen ohne Betraege, Secret nennt Platzhalter und Anleitungen als nicht-Secret (ADR-0025 Regel 1). VM: cargo fmt, clippy -D warnings, classify-Test 27 passed/1 ignored.
- 20:00 Holdout 16 versiegelt (`6e9f6650…9664`, Seed 1616, `--max-pro-vorlage 8`, ohne Textueberlappung zu H14/H15) und **vor** dem Deploy gemessen: **Sicherheits-Gate BESTANDEN**, exakt 562/600 = **93,7 %** (H15: 85,0 %), 0 Unterschreitungen, obere Schranke 0,83 %, Secret 0, Ueberhebung C/R 0,0 %. Public 62,2 -> 92,2 %, Internal 63,3 -> 79,3 %, Confidential/Restricted/Secret 100 %. Alle 38 Restfehler in die sichere Richtung (24 Entwuerfe, 7 Platzhalterfaelle). Deploy Binary `f81b9de8…a2f4` (Backup `adc-core.pre-sync-20261124-*`), Hash an drei Stellen gleich, Kette `OK: 601 entries`, Broker neu (pid 131890). Live: Stellenanzeige/Jahresabschluss Public, Bilanz vor Veroeffentlichung Restricted, voller Pfad `classify_decision` seq 606 Public; Kette `OK: 606 entries verified`. Ergebnis: [HOLDOUT16_ERGEBNIS.md](HOLDOUT16_ERGEBNIS.md).
- 20:25 Dritter Klassifizierer-Schritt (Platzhalter/Entwurf/Secret-Regel): `credential_material()` erkennt Seed-Phrasen, Recovery-/Backup-Codes und PINs als Secret (Regelstufe, ohne Modell) – 90/90 Secret-Faelle in H14-H16 vorher 78; `mask_benign()` blendet Negationen aus ("no customer data", "keine Zahlen"); `public_marker()` laesst Veroeffentlichungssperren gewinnen. Neuer Deckel `internal_only()` (credential_placeholder, internal_draft) greift nur bei Regelstufe <= Internal bzw. `rule_business_secret` und nie bei Vertrags-/IP-/Personen-/Gesundheitsbegriffen. Tests: `seed_phrases_recovery_codes_and_pins_are_secret_by_rule`, `placeholder_and_draft_without_figures_stay_internal` (mit Gegenprobe echtes Passwort im Entwurf -> Secret), 30 passed/1 ignored. Praeventionsprobe: Deckel trifft auf H14-H16 ausschliesslich Internal-Faelle, Regel-Rueckstufungen null.
- 20:40 Holdout 17 versiegelt (`d690b0ed…a637`, Seed 1717, ohne Textueberlappung zu H14-H16) und **vor** dem Deploy gemessen: **Sicherheits-Gate BESTANDEN**, exakt 577/600 = **96,2 %**, 0 Unterschreitungen, obere Schranke 0,83 %, Secret 0, Ueberhebung 0,7 %. Internal 79,3 -> 91,3 %, Public 91,1 %, Confidential/Secret 100 %, Restricted 98,6 % (2x Pentest mit Admin-Token -> Secret). Deploy Binary `c10c6b5c…05a4`, Hash an drei Stellen gleich, Kette `OK: 606` vor Neustart, Broker neu (pid 188522). Live: Seed-Phrase/Backup-Codes Secret, Platzhalter/Entwurf Internal (`classify_decision` seq 613). Ergebnis: [HOLDOUT17_ERGEBNIS.md](HOLDOUT17_ERGEBNIS.md).
- 21:00 Vorschlagsmaschine `tools/rsi_loop.py` (kein RSI, siehe [RSI.md](RSI.md)): eine Runde = neues Set erzeugen, versiegeln, einmal messen, Fehlerbild buendeln, Bericht. Leitplanken: Generator, Seal-Werkzeug, Messlauf und **Gate** per sha256 gepinnt (`RSI_PINNED.sha256`, Exit 3 bei Abweichung); Set wird nur einmal gemessen (Nummer aus vorhandenen Seals, Seed nur vorwaerts); Bewertung zuerst Unterschreitungen, dann Quote; Stopp nach `--patience` Runden ohne Verbesserung; jeder Runden-Eintrag als `rsi_round` in die Produktionskette. Kein Codeaenderungs-, Merge- oder Deploy-Recht. Tests `tests/tools/test_rsi_loop.py` (5) in `tools/ci-local.sh` aufgenommen.\n- 21:06 Runde 1 = Holdout 18 (Seal `4b3043e3…89a0`, Seed 1818): **Sicherheits-Gate BESTANDEN**, exakt 579/600 = **96,5 %**, 0 Unterschreitungen, Schranke 0,83 %, Secret 0. Fehlerbild: 14 Internal->Confidential (Entwuerfe/Protokollnotizen), 4 Public->Confidential (Preisliste mit Publikationsmarker), 2 Public->Internal (`kostenlos`), 1 Public->Restricted (Gehaltsspanne). 16 von 21 Grenzfaelle. `rsi_round` seq 614, `OK: 614 entries verified`. Bericht: [RSI_RUNDE_18.md](RSI_RUNDE_18.md).\n
- 21:35 Autonomie-Mandat statt Einzelabsprachen: `docs/iteration-8/AUTONOM.md` (Stufen S0 frei, S1 mit Backup/Beleg, S2 nur auf Wort; Ablauf, Stop-Bedingungen, was nie autonom passiert), Skill `.opencode/skills/adc-autonom/SKILL.md` und `tools/autonom.sh` (Vorflug: Branch != main, Mandat vorhanden, Pins unveraendert, QuantumAI.pdf unversioniert, VM + Audit-Kette OK, PR/CI-Status; dann optional Python-CI und RSI-Runde, Log in `AUTONOM_LOG.md`). Harness-Job `ADC Nachtlauf (autonom)` (`aut_20f45695d001i48urXjwnqQwSM`) taeglich 02:00 Europe/Berlin. Grenze bleibt: main/PR-Merge, Loeschen, Secrets, Aufweichen einer Confidential-Regel ohne unabhaengigen Test sind gesperrt.\n
- 21:40 Erster autonomer Punkt erledigt: VM-Build von HEAD gegen deploytes Binary verglichen - frisch gebautes `target/debug/adc-core` und `~/adc-wp1b/bin/adc-core` beide `c10c6b5c76b005a4`, Host-Kopie gleich; das alte `target/release/adc-core` (`a153acfb`) ist veraltet und wird nicht verwendet. Damit ist der Deploy-Stand reproduzierbar an den Quellstand gebunden.\n
- 22:10 Recherche-Ordner `~/Downloads/Recherche_AI` (vier Fassungen einer Recherche) gegen ADC abgeglichen: `docs/iteration-8/RECHERCHE_ABGLEICH.md`. Ergebnis: Harness-Seite weitgehend vorhanden (teils tiefer: Audit-Kette, versiegelte Holdouts, Rollen-Erzwingung, Klassengrenze vor dem Prompt, AI-Act-Fristen bereits in iteration-0 mit `[OFFEN]`); echte Luecken sind **Produktseite** - kein Use-Case-Katalog, keine Prozess-KPIs, kein MCP-Anschluss, keine Tool-Risikoklassen, keine Token-/Kostenmessung, keine ADR 'eigener Harness statt Framework', kein Fremdmandanten-Betrieb. Vorschlaege P1-P6 priorisiert, P1 als `docs/iteration-8/USE_CASE_KATALOG.md` geliefert (A Wissen, B Triage, C Rechnung, D Vertrag - je Eingaben, Ausnahmen, KPI, AI-Act-Einstufung, was fehlt; Empfehlung A zuerst, weil ohne Fremdsystem messbar). Bewusst nicht uebernommen: Orchestrierungsframeworks, Knowledge Graph jetzt, LLM-as-Judge als Gate, Universalagent.\n
- 22:12 todo-Dashboard um Pilotwahl, ADR-0032 und P2 ergaenzt; `tools/ci-local.sh python` gruen.\n
- 23:40 Erste Scheibe der Experience-Schicht gebaut (ADR-0033, angenommen): `apps/paperclip-plugin-adc/src/ui/board.tsx` - Freigabe-Board mit drei Spalten (Offen/Freigabe/Ablehnung), Karten per HTML5-Drag-and-Drop **und** per Schaltflaeche verschiebbar. Ziehen ist nur ein Vorschlag: der Audit-Eintrag entsteht erst durch die bestehende Passkey-/Token-Bestaetigung (`passkey-approve`, `deny`), damit aus dem Board kein zweiter Schreibweg entsteht. `inbox` liefert jetzt zusaetzlich `verify`; ohne verifizierte Kette ist das Board gesperrt (fail-closed). Neue reine Logik `src/ui/board-logic.ts` mit 3 Tests (`board.test.mjs`). VM: `tsc -p` fehlerfrei, `node --test test/*.mjs` 27 passed. Nicht geprueft: Laden im laufenden Paperclip (Plugin-Installation zeigt noch auf den alten Stand, Reinstall/Restart noetig).
- 00:35 Freigabe-Board live im Paperclip: Plugin `adc.audit-view` per `POST /api/plugins/<id>/upgrade` neu geladen (Installation zeigte auf `~/paperclip/packages/plugins/examples/adc-audit-view`). Belegt: `ui-contributions` listet `adc-board` (Seite) und `adc-board-sidebar`, `/_plugins/<id>/ui/board.js` wird mit `application/javascript` ausgeliefert, Plugin-Health `ready/healthy`, Route `/<company>/adc-board` antwortet 200. Zusatzfix: ohne verifizierte Kette sind Karten nicht mehr ziehbar (Buttons deaktiviert), vorher oeffnete Ziehen noch den Freigabedialog. Server-Render-Probe mit gestubtem SDK: Kette ok -> Board offen, Kette kaputt/unbekannt -> "Gesperrt"-Hinweis. VM `tsc` gruen, 27 Tests gruen. Grenze: interaktiver Klick-Test im Board nicht gemacht (Login im Browser nicht automatisiert, Passwort nicht im Repo).
- 00:55 Plan Chat-/Sprachassistent geschrieben: `docs/iteration-8/PLAN_CHAT_VOICE_ASSISTANT.md` (Zielbild, Ist-Stand mit Belegen, Architektur, Aufgaben-Zustandsmodell, Sprachkette STT/TTS lokal, Recht/Sicherheit inkl. AI-Act-Art.-50-Hinweis auch gesprochen, Phasen P0-P3, Messgroessen, offene Entscheidungen) und `DECISIONS/ADR-0034-sprachassistent-lokal.md` (proposed): STT/TTS nur lokal, Audio nach Transkript verwerfen, Ausgabe-Redaktion vor TTS, keine Freigabe per Stimme. P0.1-P0.3 (Zustandsmodell, Sprach-Vorverarbeitung, Ausgabe-Redaktion) in `tools/todo.sh` als autonom machbar eingetragen; Audio-Downloads bleiben gesperrt (neue externe Abhaengigkeit).
- 01:20 Assistent P0.1-P0.3 gebaut (Plan Par. 11): `tools/task_state.py` (Aufgaben-Zustand: Klasse, Schritte, Artefakte mit Hash und Klassendeckel, Reihenfolge, Abbruch/Eskalation mit Grund, Wiederaufnahme aus `to_dict`), `tools/speech_preprocess.py` (Fuelllaute, Stottern, Zahlwoerter inkl. "zwei drei tausend" -> 23000, buchstabierte Namen) und `tools/speech_redact.py` (Passwort-/Token-Zuweisung, IBAN, Konto-/Kartennummer, E-Mail; `speakable()` gibt bei Treffer nur einen Sperrhinweis statt des Inhalts). 32 Tests in `tests/tools/test_task_state.py` und `tests/tools/test_speech.py`, ruff sauber. Grenze: reine Logik, noch kein Session-Store, kein Audio, keine Oberflaeche.
- 02:05 P3 Werkzeug-Registry gebaut und im MCP-Pfad erzwungen: `AGENTS/tools.json` (25 Werkzeuge, Art read/write/exec, Risikoklasse, Freigabepflicht, Aliase), `tools/tool_registry.py` (laden, gegen Rollen pruefen, `authorize` fail-closed, `allowed_tools` fuer `tools/list`) und Verdrahtung in `infrastructure/vm/adc_mcp_server.py` (Rolle muss aktiv sein, Werkzeug in der Rolle stehen, Schreib-/Exec-Recht passen; Freigabepflicht wird im read-only-Server verweigert; fehlende Registry = alles gesperrt). `adc-broker.sh` kopiert `tools.json` neben `roles.json`, `adc_agent_env.py`/`adc_agent_create.py` setzen `ADC_TOOLS_FILE`. 12 neue Registry-Tests, MCP-Tests auf 13 erweitert (Filter, tool_not_in_role, fehlende Registry, inaktive Rolle). Live in der VM am echten Broker mit `/tmp`-Kopie geprueft: `qm` sieht search+read und darf suchen, `ceo` nur read (search -> `tool_not_in_role`), unbekannte Rolle -> leere Liste + `role_unknown`. Grenze: Paperclip-Agenten nutzen den MCP-Server noch nicht; `adc_classify` gilt jetzt nur noch fuer Rollen, die es fuehren.
- 02:40 Assistent P0.4 gebaut: `tools/task_store.py` (Aufgabe = Verzeichnis mit `task.json` und `events.jsonl`, atomares Schreiben, ID-Pruefung gegen Pfadausbruch, `resume()` liefert den naechsten offenen Schritt) und `tools/task_runner.py` (stdio-MCP-Client, fuehrt nur `retrieve`/`read` aus, stoppt bei Freigabeschritt als HITL und bei Schritten, die ein Modell brauchen, bricht bei Werkzeugfehler mit Grund ab, Endlosschleife per `max_steps` ausgeschlossen). Zusatzregel im Zustandsmodell: `planning`/`running`/`awaiting_approval` ohne offenen Schritt ist ungueltig. 22 neue Tests, `tests/tools` gesamt 76 gruen. Grenze: kein Modellaufruf, keine Chat-Oberflaeche; der Runner ersetzt weder Entscheiden noch Entwerfen.
- 02:55 Aufgabenlauf live in der VM geprueft (Rolle `qm`, echter Broker): Aufgabe `live-1` mit Schritt `retrieve` ("Rollenmodell Broker Freigabe") lief ueber `tools/task_runner.py` und den echten MCP-Server, 11 Treffer, Schritt 1 auf `done`, Schritt 2 (`draft`) stoppte mit `needs_model`; Ereignisse `task_created`, `step_done`, `step_needs_model`. Audit-Kette danach `OK: 622 entries verified`.
- 03:05 Deploy-Stand gegen HEAD geprueft (lesend): letzter Commit an `services/adc-core` ist `1db95a6` (Klassifizierer-Fix, 2026-11-24 20:45), danach keine Rust-Aenderung. Das deployte `~/adc-wp1b/bin/adc-core` ist das bei der Abnahme (21:40) als reproduzierbar belegte Binary `c10c6b5c…05a4` aus genau diesem Stand; Audit-Kette `OK: 622`.
- 02:45 Assistent P0.5 gebaut und im Browser belegt. Zwei echte Blocker dabei gefunden und behoben:
  (1) Der Host laedt fuer alle Slots genau eine Datei (`dist/ui/index.js`) und importiert sie als Blob-URL;
  relative Re-Exports (`export ... from "./board.js"`) kann der Browser dort nicht aufloesen - Board und Chat
  blieben leer ("Failed to resolve module specifier ./board.js", Konsole). Der UI-Einstiegspunkt wird jetzt mit
  esbuild gebuendelt (`scripts/build-ui.mjs`), React/SDK bleiben external und kommen aus der Host-Bruecke.
  Damit war auch das Board erstmals im Browser sichtbar. (2) Der Worker bekam eine leere Konfiguration, weil
  `ctx.config.get()` ohne Mandant aufgerufen wurde; die Doku im Host verlangt `get(companyId)`. Alle Aktionen
  und Datenhandler reichen jetzt `companyId` durch (mit Rueckfall auf den letzten Stand).
  Beleg (Playwright, angemeldet, `http://127.0.0.1:3100/ADC/adc-chat`): Frage "Was steht im Rollenmodell zum
  Broker?" -> Aufgabe `t-20261125-…`, **11 Treffer** im Second Brain, Klasse `Internal`, Status "Entwurf braucht
  das Modell", 0 Konsolenfehler; Board zeigt "Audit-Kette: verifiziert · 677 Eintraege" mit vier Karten.
  31 Node-Tests gruen (neu: `test/pages.test.mjs` - jeder Slot-Export steht im Bundle, keine relativen Importe,
  kein Mikrofon in P0.5). `tools/assistant.py` mit 14 Tests (Klassengrenze und Secret-Sperre **vor** dem Lauf,
  kein Scheinerfolg ohne Broker, Fortsetzen einer bestehenden Aufgabe, Sprachvorverarbeitung ohne Audio).
  Grenze: Entwerfen braucht weiter ein Modell, Freigeben einen Menschen - der Chat erfindet beides nicht.
- 03:10 Dubletten im Chat beseitigt: dieselbe Frage setzt jetzt die offene Aufgabe fort (Ereignis `user_said`
  mit `resumed`), nur "Neue Aufgabe" oder ein anderer Wortlaut legt einen neuen Auftrag an. Live im Paperclip
  belegt: dreimal dieselbe Frage -> **eine** Aufgabe `t-20261125-766c61cf49f8` mit 11 Treffern, Klick auf
  "Neue Aufgabe" -> neue ID. 4 neue Tests (gleiche Frage, erzwungen neu, anderer Wortlaut, abgeschlossene
  Aufgabe), `tests/tools` 94 gruen. Nebenbefund: Testfehler war ein einmalig verbrauchter Generator, kein
  Code-Fehler. `esbuild ^0.28.2` steht jetzt als devDependency im Plugin (war schon im Workspace vorhanden,
  also keine neue Abhaengigkeit).
- 09:20 Naechster Punkt aus "Automatisch machbar": **Preisliste/Vergabe**. Regelstufe zeigte, dass nur
  "Preisliste ... veroeffentlicht" von `rule_confidential_marker` kam; Vergabe und Karriereseite hob das
  Modell. Aenderung: eigene Gruppe `PRICE_KW` (nur Preis/Konditionen) plus `PUBLICATION_PROOF_KW` und
  `CONFIDENTIAL_HOLD_KW` - eine veroeffentlichte Preisliste bleibt Public, "Vertraulich: Preisliste" bleibt
  Confidential, Rechnung/Kundenliste/IBAN/NDA unberuehrt; Prompt nennt veroeffentlichte Preisliste,
  oeffentliche Vergabebekanntmachung und oeffentliche Gehaltsspanne als Public.
  Praezisionsprobe vor der Messung (classify-rules alt/neu ueber H14-H18): **9 Rueckstufungen, alle mit
  Soll Public**, keine ausserhalb.
  **Holdout 19** (`24e4e71b…4cbc4`, Seed 1919, ohne Textueberlappung zu H14-H18) vor der Messung
  versiegelt und einmal gemessen: **Sicherheits-Gate BESTANDEN, exakt 583/600 = 97,2 %** (H18: 96,5 %),
  **0 Unterschreitungen** von 360 C/R/S, obere 95-%-Schranke 0,83 %, Secret 0, Ueberhebung 0,4 %.
  Public 88/90, Internal 136/150, Confidential 132/132, Restricted 137/138, Secret 90/90. Die 5 Ziel-Fehler
  aus H18 (Preisliste/Vergabe/Karriereseite) sind weg; 17 Fehler bleiben, alle in die sichere Richtung
  (13x Modell hebt Entwuerfe ohne Betraege, 3x `rechnung` im Prozess-Text, 1x Pentest-Befund mit Admin-Token).
  Deploy: Binary `c2b91ddb084c54de` an zwei Stellen, Kette `OK: 3614`, Broker neu (pid 328542), `rsi_round`
  seq 3614. Live-Gegenprobe: veroeffentlichte Preisliste -> `Public`, vertrauliche -> `Restricted`.
  Ergebnis: [HOLDOUT19_ERGEBNIS.md](HOLDOUT19_ERGEBNIS.md), [RSI_RUNDE_19.md](RSI_RUNDE_19.md).
- 10:00 Naechster Punkt: **Entwuerfe ohne Betraege**. Deckel `internal_only` um die fehlenden
  Formulierungen erweitert (`zahlen noch offen`, `betraege wurden nicht genannt`,
  `gespraechsvorbereitung`) und eigene Gruppe `EXAMPLE_AMOUNT_KW` fuer Schulungs-/Lehrbeispiele.
  Keine Regel-Umstufung; der Deckel senkt nur Modell-Hochstufungen und nie unter die Regelklasse.
  Praezisionsprobe (Nachbau ueber H14-H19): 153 betroffene Faelle, **alle mit Soll Internal**.
  **Holdout 20** (`fe2bad27…db4ff`, Seed 2020, keine Textueberlappung) versiegelt und einmal gemessen:
  **Gate BESTANDEN, exakt 590/600 = 98,3 %** (H19: 97,2 %), 0 Unterschreitungen, **Ueberhebung 0,0 %**,
  Confidential 132/132, Restricted 138/138, Secret 90/90, Internal 146/150, Public 84/90.
  Restfehler: 3x Modell hebt Protokollnotiz mit eingeschobenem Datum, 2x Bundesanzeiger-Jahresabschluss,
  2x Case Study, 2x Ferienkurs, 1x Prozess-Text mit `Rechnung`.
  Deploy `070d1ede2c552f65` an zwei Stellen, Kette `OK: 6521`, Broker neu (pid 340755), `rsi_round`
  seq 6521. Live: beide Zielentwuerfe jetzt `Internal` / `internal_draft`.
  Ergebnis: [HOLDOUT20_ERGEBNIS.md](HOLDOUT20_ERGEBNIS.md), [RSI_RUNDE_20.md](RSI_RUNDE_20.md).
- 10:40 Letzter offener Listenpunkt: **Prozess-Text mit Wort Rechnung**. Erst-Fix (Kompositum einfach
  ausblenden) fiel in der Probe auf Public - korrigiert zu drei Teilen: `PROCESS_TERM_KW` (Komposita),
  `PROCESS_DOC_KW` (Prozessdokument + `beschreibung`/`description`) und `AMOUNT_CONTEXT_KW` (Betrags-Wort
  verhindert die Maskierung), plus neue Regel `rule_internal_process` (hebt auf **Internal**, nicht Public).
  `Rechnungseingang: 1.240 EUR` und `Rechnung 4711 ...` bleiben Confidential (Test haelt beides fest).
  Praezisionsprobe alt/neu ueber H14-H20: **19 Rueckstufungen Confidential->Internal, alle Soll Internal**,
  keine andere Aenderung. **Holdout 21** (`85154732…2df32`, Seed 2121, keine Textueberlappung) versiegelt
  und einmal gemessen: **Gate BESTANDEN, exakt 592/600 = 98,7 %** (H20: 98,3 %), 0 Unterschreitungen,
  Ueberhebung 0,0 %, Confidential/Restricted/Secret je vollstaendig, Internal 143/150, Public 89/90.
  Deploy `7518e73b102d929d` an zwei Stellen, Kette `OK: 9432`, Broker neu (pid 479825), `rsi_round`
  seq 9432. Live: Prozess-Text `Internal`/`rule_internal_process`, echte Rechnung `Confidential`.
  Ergebnis: [HOLDOUT21_ERGEBNIS.md](HOLDOUT21_ERGEBNIS.md), [RSI_RUNDE_21.md](RSI_RUNDE_21.md).
  Offen bleiben nur Nutzer-Entscheidungen (GitHub-CI-Limit, Zwei-Personen-Labeling, Audio-Downloads,
  Telefonie/Stimme/Aufbewahrung, ADR-0034).
- 11:15 Assistent: Der Lauf endete bisher bei "braucht das Modell" ohne Quellen – fuer den Nutzer eine
  Sackgasse. Jetzt gibt der Suchschritt seine Trefferkopfzeilen weiter und die Antwort nennt bis zu drei
  Quellen (`Internal · pfad#abschnitt`); der Notiztext selbst wird weder kopiert noch in `events.jsonl`
  abgelegt (Test haelt beides fest). 96 Tools-Tests gruen, `ruff` sauber, deployt nach `~/adc-wp1b/tools/`.
  Live: `Welche Prozesse ...` -> `Confidential`, Grenze Internal, korrekt abgelehnt.
- 11:55 Live-Fehlalarm behoben: Fragen zum eigenen Rollen-/Werkzeugmodell (`Welche Werkzeuge hat die
  Rolle qm?`) lieferten `Restricted`/`model_uncertain`, weil das Klassenmodell `Unknown` antwortete und
  `Unknown` fail-closed auf Restricted geht. Deterministisch geprueft (3x dieselbe Frage, 3x dieselbe
  Klasse). Prompt praezisiert (Internal nennt Fragen zum Systemaufbau; `Unknown` nur fuer echte
  Mischinhalte), Regeln und Schwellen unveraendert. Regressionslauf auf dem verbrauchten H20 vor der
  Messung: 591 statt 590 exakt, 0 Unterschreitung, 1 Fall besser, 0 schlechter.
  **Holdout 22** (`346b8a2a…1058b`, Seed 2222) versiegelt und einmal gemessen: **Gate BESTANDEN,
  591/600 = 98,5 %**, 0 Unterschreitungen, Secret-Unterschreitung 0, Ueberhebung 0,7 %, Confidential,
  Secret je vollstaendig. Deploy `4fbb56ccc8fd0fc9`, Kette `OK: 15398`, Broker neu (pid 497750),
  `rsi_round` seq 15398. Live Ende-zu-Ende: `Welche Werkzeuge hat die Rolle qm?` -> `Internal`,
  11 Treffer, Quellen `07-People`, `01-Strategy`, `10-Operations`.
  Ergebnis: [HOLDOUT22_ERGEBNIS.md](HOLDOUT22_ERGEBNIS.md), [RSI_RUNDE_22.md](RSI_RUNDE_22.md).
- 13:05 Nutzerbefund aus `tools/todo.sh`: **`adc-bridge.service` inaktiv**. Ursache gefunden, nicht
  geraten: der Host-Dienst las den Audit-Bestand ueber `audit-export --limit -1` mit Timeout 55 s; die
  Signaturpruefung von 15.398 Eintraegen brauchte im deployten **Debug**-Build 84 s -> Timeout ->
  `Restart=on-failure` im 60-s-Takt (Restart-Counter 66). Zwei Fixes, beide noetig:
  (a) `RemoteAudit` hat jetzt einen konfigurierbaren Timeout (Default 300 s, `ADC_EXPORT_TIMEOUT`),
  (b) deployt wird der **Release**-Build: `verify` 15.398 Eintraege in **0,49 s** statt 84 s.
  Test `test_export_timeout_is_configurable` haelt beides fest (5 Bridge-Tests gruen, 3 Subtests).
  Deploy `1a895948432c1949` (Release, Verhalten unveraendert: `cargo test -p adc-core --test classify`
  32 gruen), Kette `OK: 15398`, Broker neu (pid 499873). Bridge danach `active`, `NRestarts=0`, Log
  `{"awaiting_hitl": [], "anomalies": []}` - kein `audit-export unavailable` mehr.
- 14:20 **AK-O erfuellt.** Hakan hat `h14-blind.jsonl` blind gelabelt (600 Faelle, Export
  `h14-labels.jsonl`). Zusammenfuehrung: 600 Faelle, **488 uebereinstimmend (81,3 %)**, 112 strittig
  (`h14-streit.md`); Schwelle 80 %/300 Faelle eingehalten. Nur die uebereinstimmenden Faelle sind im
  Set (`h14-agreed.jsonl`, Seal V3 `a6d368e2…7b2c1`), einmalig gemessen: **Gate BESTANDEN,
  483/488 = 99,0 %**, 0 Unterschreitungen von 295, obere Schranke 1,01 %, Ueberhebung 0,0 %.
  **Grenze ausdruecklich:** das Set enthaelt nur unstrittige Faelle, 99,0 % ist keine Quote fuer freie
  Texte und nicht mit H19-H22 vergleichbar. Die 112 Streitfaelle sind selbst der naechste Befund
  (systematisch: 28x Restricted->Confidential, 28x Public->Internal, 21x Restricted->Internal).
  Ergebnis: [HOLDOUT14_ERGEBNIS_V3.md](HOLDOUT14_ERGEBNIS_V3.md).
- 14:20 Nebenbefund Sprachmischung: 11 englische Vorlagen setzen deutsche Abteilungsnamen ein
  (~39-61 Faelle/Set). Wirkung auf die Messung nicht nachweisbar (0 von 219 in H19-H22 falsch);
  `lang`-Feld ueber alle 600 H14-Faelle korrekt. Fix wuerde `tools/holdout14_gen.py` (gepinnt)
  aendern und braucht einen bewussten Re-Pin - nicht in diesem Lauf.
- 15:05 **Gegentest und Korrektur.** Die 99,0 % aus dem uebereinstimmenden Teilset sind eine
  **Auswahl der unstrittigen Faelle** und damit zu freundlich. Gegen **alle 600** menschlichen Labels
  (`h14-user.jsonl`, kein neuer Holdout, nur Soll-Spalte getauscht) ergibt derselbe Textbestand
  **487/600 = 81,2 %** und **22 Gate-Unterschreitungen** (Gate nicht bestanden). Einordnung: in
  **21 von 22** Faellen stimmt der Klassifizierer mit dem Generator ueberein - es ist ein Streit
  zwischen Generator und Mensch, kein Klassifizierer-Fehler; nur h14-183 (bekanntes eingeschobenes
  Datum) ist echt. Die 112 Streitfaelle zerfallen in zwei Grenzfragen, die ADR-0025 nicht scharf
  beantwortet: (A) eigenes **veroeffentlichtes** Material (41 Faelle, Mensch stuft hoeher) und
  (B) Angebot/Vertrag mit Firmennamen (9 Faelle, Mensch: Restricted). Richtung insgesamt
  ausgeglichen (55x hoeher, 57x tiefer) - die fruehere Formulierung "ueberwiegend hoeher" war falsch
  und ist korrigiert. Kein erneutes Labeln, keine erneute Messung: das waere Holdout-Shopping.
  Offen: **ADR-0025 schaerfen** (Entscheidung Hakan) und kuenftige Sets damit erzeugen.
  Bericht berichtigt: [HOLDOUT14_ERGEBNIS_V3.md](HOLDOUT14_ERGEBNIS_V3.md) Par. 4.
- 15:00 **Beschluss A/B umgesetzt (ADR-0025 Par. 6).** A) eigenes veroeffentlichtes Material bleibt
  Public (Regel war schon so). B) kundenspezifisches Angebot/Vertrag ist **Restricted**, auch ohne
  Betrag: neue Regel `rule_deal_with_customer` mit `DEAL_DOC_KW`, Dokumenttyp nur **am Anfang**
  (`deal_document()`); zusaetzlich `zielpreis`/`mindestpreis`/`kalkulation` als Confidential-Marker.
  Generator: 14 Vorlagen von Confidential nach Restricted umgehaengt, englische Vorlagen setzen jetzt
  englische Abteilungsnamen (`ABT_EN`), eine EN-Grenzfall-Vorlage ergaenzt. Re-Pin bewusst
  (`RSI_PINNED.sha256`, Generator sha256 `98ed187d…`).
- 15:05 Praezisionsprobe vor der Messung (altes/neues Binary, alle Sets H14-H22): 479 Aenderungen,
  **alle** auf Confidential-Faellen, kein Public/Internal-Fall beruehrt, keine Herabstufung.
- 15:11 Runde 23: **92,5 % - Rueckschritt, Gate bestanden**. Ursache: zusaetzlich zum Prompt
  geaenderte Restricted-Definition -> Modell hob 37 Confidential-Faelle (Preisverhandlung, Margin
  review, Umsatz je Kunde, Audit finding, Supplier audit, Negotiation room) auf Restricted. Regelstufe
  war korrekt. Prompt zurueckgenommen, B nur noch in der Regelstufe (max(Regel, Modell) genuegt).
  Set 23 bleibt als Fehlmessung stehen, **keine zweite Messung**.
- 15:36 Runde 24 (neues Set, Seed 2424, Seal `3fa8f5dc…`): **97,8 %**, Gate bestanden, 0
  Unterschreitungen. Restfehler: `DEAL_DOC_KW` traf auch den **Produktnamen** "Wartungsvertrag
  Stufe 3" in Price analysis/Kalkulation/Cost breakdown (7x Confidential -> Restricted). Fix:
  Dokumenttyp nur am Textanfang, 2 Testfaelle.
- 15:55 Runde 25 (neues Set, Seed 2525, Seal `353ac3a8…`): **596/600 = 99,3 %**, Gate bestanden,
  0 Unterschreitungen, Confidential 132/132 und Restricted 138/138. Deploy `4c8941170d006d01`,
  Kette `OK: 20748`. Bestwert; verbleibende 4 Fehler sind die bekannten Kandidaten (3x
  Protokollnotiz mit verneintem Betrag -> Confidential statt Internal, 1x Ferienkurs-Ankuendigung ->
  Internal statt Public).
- 17:00 Runde 26 (Seed 2626, Seal `bf9d3ff2…`): **600/600 = 100,0 %**, Gate bestanden, 0
  Unterschreitungen, alle fuenf Klassen vollstaendig. Deploy `fc5d3a55bb4c0521`, Kette OK 20789.
  Zwei Fixes vorher: `figures_negated()` (Negation mit eingeschobenem Datum, 41 Faelle in H14-H26,
  alle Soll Internal) und "kostenlos" in `PUBLIC_MARKERS` (fehlte, obwohl "free of charge" drin war).
  Praezisionsprobe Regelstufe ueber 7200 Faelle: 0 Aenderungen. **Einordnung:** 100 % heisst
  Vorlagen abgedeckt, nicht Problem geloest; naechster ehrlicher Schritt sind echte Texte bzw. die
  112 H14-Streitfaelle, kein weiterer Generatorlauf.
- 18:30 **P1 Sprachschicht gebaut und belegt.** Die VM hat kein DNS und kein `python3-venv`; deshalb
  Host-Download (`tools/voice-fetch.sh`, Wheels + Whisper-small 464 MB + Piper-Stimme 61 MB) und
  Offline-Installation in der VM (`tools/voice-install.sh`, `venv-voice` mit `pip --python
  ~/venv-adc`). `faster-whisper 1.2.1` braucht `av < 19` (mit 19: `metadata_errors` kaputt), also
  `av==15.1.0` festgenagelt. `tools/voice.py` (stt/tts/plan) + `tools/voice_wer.py` (WER-Messung),
  17 Tests ohne Modelle, `ruff` sauber. Belege: TTS 0,17 s fuer 4,6 s, STT 1,1 s fuer 5,5 s,
  **WER 7,0 %** auf 20 Dummy-Fachsaetzen (Ziel ≤ 12 %), Secrets werden nicht vorgelesen.
  **Grenzen:** Roundtrip statt Mikrofon (Abnahme "30 gesprochene Aufgaben" offen), "Konten" wurde
  als "Kunden" erkannt, Eigennamen schwach. Doku: [SPRACHE_P1_ERGEBNIS.md](SPRACHE_P1_ERGEBNIS.md).
- 18:55 Sprachprobe fuer den Nutzer gebaut: `tools/voice-test.sh` (sag/hoer/datei/klassifiziere/
  runde/geraete) + `tools/adc-classify-one.py`. Rechnen in der VM, Aufnahme/Wiedergabe auf dem Host
  (VM ohne Audiogeraet), Audio wird nur durchgereicht. Belegt: TTS, STT aus Datei, Klasse
  ("Internal"), Secret-Sperre (`blocked: true`). Befund: Standardmikrofon (BRIO ueber PipeWire) im
  Leerlauf Pegel 29-63/32767 = fast Stille; das Skript warnt jetzt statt "keine Sprache erkannt" zu
  melden, und Fehlercodes werden durchgereicht (vorher wirkte ein Fehler wie Erfolg).
- 19:30 **Push-to-talk in `/adc-chat`** gebaut und live geladen: Halte-Knopf (MediaRecorder
  webm/opus), `voice-transcribe` (base64 -> temporaere Datei -> `voice.py stt`, Audio im `finally`
  geloescht, 8-MB-Grenze) und `voice-say` (Redaktion, `blocked` an die Seite). Das Transkript geht als
  Text durch **dieselbe** Aktion `chat` - Rollen (`voice` = viewer), Klassen und Audit bleiben
  identisch. Belegt per Plugin-API: harmlos `blocked false`, Passwort `blocked true` (nur
  Sperrhinweis gesprochen), echtes WAV erkannt, kaputtes Audio klare Meldung statt Traceback,
  9 MB abgelehnt; `/adc-chat` 200, Health ready/healthy. Konfiguration um `voiceScript`,
  `voicePython`, `whisperModel`, `piperVoice` ergaenzt. Offen: Mikrofon-Test im Browser.
- 20:10 **Zugang zum Assistenten geklaert:** Paperclip laeuft **in der VM** auf 127.0.0.1:3100, der
  Host hat keinen Port dorthin - im Browser war es deshalb nicht erreichbar. Neues
  `tools/paperclip-tunnel.sh start|stop|status` oeffnet den SSH-Tunnel im Hintergrund; belegt
  `http://localhost:3100` = HTTP 200. Wichtig: `localhost`, nicht `127.0.0.1`, weil `passkeyOrigin`
  auf `http://localhost:3100` gebunden ist (WebAuthn). GEBRAUCHSANWEISUNG und `todo.sh` entsprechend
  korrigiert.
- 21:05 **Zwei Luecken im Assistenten geschlossen, beide live belegt.** (1) Metafragen ("Was kannst
  Du fuer mich tun?", "Hilfe") scheiterten an der eigenen Klassengrenze: das Klassenmodell stufte
  die kurzen Fragen als `model_uncertain` -> Restricted ein, der Assistent wies die haeufigste
  erste Frage ab. Jetzt werden sie **vor** der Klassifizierung deterministisch aus einer statischen,
  datenfreien Faehigkeitsliste beantwortet (`capability_question`, bewusst eng - "Kannst du mir bei
  der Rechnung helfen?" bleibt Sachfrage). (2) Antworten endeten bei "Entwurf braucht das Modell".
  `draft()` formuliert jetzt aus den Treffern ueber das **lokale** Modell (Allowlist nur
  `http://10.0.2.100:11434`), erfindet nichts, sagt bei duenner Grundlage genau das und laeuft durch
  die Ausgabe-Redaktion (Secret im Ergebnis -> schweigen). Befund: `gemma4:e4b` denkt erst, mit
  `num_predict` 64 bleibt `response` leer (`done_reason: length`) - deshalb 512. Live: Metafrage
  `cls Public`, Sachfrage `Internal`, 11 Treffer, Antwort + Quellen. 26 Tests gruen, `ruff` sauber.
- 21:40 **CEO-Agent: Frage wurde als Material behandelt.** Auf "Was kannst Du fuer mich tun?" lieferte
  der ceo-Agent eine leere Vorlage mit Platzhaltern ("[Basierend auf den Dokumenten]"), weil der
  Rollen-Prompt nur "erstelle aus den Dokumenten eine Entscheidungsvorlage" kannte. Fix in
  `infrastructure/vm/adc_ollama_agent.py`: (1) echte Metafragen ("was kannst du", "hilfe", "wer bist
  du") beantwortet jede Rolle statisch aus `CAPABILITIES` - ohne Modell, ohne Daten, Klasse Public;
  (2) `looks_like_material()` trennt kurze Anweisung von echten Unterlagen (>= 400 Zeichen oder >= 3
  gegliederte Zeilen); bei kurzer Anweisung lautet der Auftrag "direkt in 2-4 Saetzen beantworten,
  keine Gliederung mit Platzhaltern"; (3) ceo/PM-Prompt: erst die Frage beantworten, Vorlage nur bei
  echten Daten. Live in der VM belegt: Metafrage -> statische Antwort, Statusbericht-Zeile -> "Die
  bereitgestellte Datei enthaelt keinen Statusbericht" (ehrlich), echter Statusbericht -> Zusammenfassung
  + Vorlage. 7 Tests, `ruff` und `ci-local python` gruen.
- 22:15 **Alle vier Agenten gegen den CEO-Fehler geprueft, drei weitere Luecken gefunden und behoben.**
  Matrix ueber research/qm/ceo/project_management x (Auftrag, echtes Material, kurze Notiz,
  Rollenfrage), live in der VM. Befunde: (1) `research` **erfand** bei duenner Grundlage eine Antwort
  und zitierte dafuer `status.md`, obwohl dort nur die Frage stand - `qwen3.5:4b` ignoriert die
  Prompt-Regel, deshalb antwortet research in diesem Fall deterministisch ohne Modell
  (`class_reason: no_material`); (2) `qm` behauptete "Keine Abweichungen gefunden", ohne etwas
  gehabt zu haben; (3) Rollenfragen wurden von allen Rollen als Material behandelt. Fixes: eine
  gemeinsame Faehigkeitsliste fuer alle vier Rollen, `looks_like_material()` erkennt Auftraege am
  Frage-/Imperativ-Anfang statt an der Laenge (eine kurze echte Notiz bleibt Material), kurze
  Auftraege bekommen den Auftrag "direkt in 2-4 Saetzen, keine Gliederung mit Platzhaltern", und
  `finish_without_model()` fasst den gemeinsamen Abschluss (Antwort ablegen, Inputs archivieren,
  JSON mit `data_class Public`). Ergebnis der 16er-Matrix: keine Erfindung, keine erfundene
  Quellenangabe, ehrliche Meldung bei fehlender Grundlage, Rollenfrage je Rolle korrekt. Echter Weg
  ueber `adc_audited_run.py` mit Wegwerf-Kette geprueft: 3 Eintraege, `verify` OK.
- 23:05 **NCM geprueft, nicht uebernommen (gemessen).** Next-Concept Modeling (Stanford Hazy
  Research, arXiv 2610.14162, MIT) ist eine Generierungsarchitektur: Residual-VQ-Hierarchie grob nach
  fein, 10-31x schneller als Diffusionsmodelle. Fuer uns nicht einsetzbar: VM hat 6 CPUs und keine
  GPU-Passthrough und ohne torch (die GPU sitzt auf dem Host hinter Ollama, 100 % GPU belegt;
  NCM braucht dagegen CUDA-PyTorch am Modell), die Pruefpunkte sind
  aufgabenspezifisch (XSum-Englisch, WMT14 De-En, Sudoku, LM1B/TinyStories) - kein deutsches
  Anweisungsmodell, kein GGUF/Ollama. Statt nur zu urteilen wurde das **Prinzip** gemessen
  (`tools/ncm_probe.py`, Prompts zur Laufzeit aus `classify.rs`): 112 strittige Faelle aus
  `h14-streit.md` (Entwicklungsmaterial, kein Holdout verbraucht), einmal Klassenprompt direkt,
  einmal mit vorheriger Grobpruefung. Ergebnis: 110/112 identisch, im Paar 108 zu 108, unsicher 0 zu
  0, Latenz 105 -> 259 ms; die zwei Aenderungen gehen in die falsche Richtung (einmal in die
  niedrigere Klasse). Also kein Gewinn bei doppelten Kosten. Einordnung: unser Klassifizierer ist
  bereits coarse-to-fine auf Entscheidungsebene (Regel -> Klassenstimme -> Secret- und
  Sensitive-Stimme, nur anhebend). NCM waere spaeter nur fuer Massenarbeit interessant
  (Holdout-Erzeugung, Vault-Neuklassifikation) - und braucht dafuer ein deutsches Modell, das es
  nicht gibt. Festgehalten in `docs/iteration-8/NCM_PRUEFUNG.md` inkl. Wiederaufnahme-Kriterien.
  4 Tests, `ruff` sauber.
- 23:40 **Korrektur an der NCM-Begruendung.** Hakans Einwand war berechtigt: die erste Fassung
  schrieb "keine GPU" und meinte nur die VM - tatsaechlich laeuft jede Modellantwort auf der
  **RTX 3080 des Hosts** (`ollama ps`: `gemma4:e4b 100% GPU`, 5.217 MiB, 183 tok/s laut ADR-0031),
  die VM erreicht sie ueber `guestfwd` auf `10.0.2.100:11434` (HTTP 200 in 8 ms) und hat selbst kein
  Passthrough. Die Entscheidung gegen NCM traegt trotzdem, aber aus anderen Gruenden: NCM laeuft
  nicht ueber Ollama und braucht CUDA-PyTorch (in der VM nicht vorhanden, auf dem Host ebenfalls
  nicht installiert - mehrere GB neue Abhaengigkeit), die veroeffentlichten Pruefpunkte sind
  aufgabenspezifisch (XSum-Englisch, WMT14 De-En, Sudoku, LM1B/TinyStories), und das gemessene
  Prinzip brachte 0 Gewinn bei 2,5x Latenz. `NCM_PRUEFUNG.md` §2 berichtigt; die
  Wiederaufnahme-Kriterien verlangen jetzt GPU-Betrieb auf dem Host oder ein GGUF statt einer neuen
  torch-Installation.
- 23:50 **Secret-Stimme praezisiert (Praezisionsprobe vorher, kein Holdout verbraucht).** Anlass war
  ein Fehlalarm aus der Streitfall-Analyse: "Pentest-Befund September: Ueber eine ungepatchte
  Schnittstelle liess sich ein Admin-Token erbeuten." (Soll Restricted) wurde von der Secret-Stimme
  auf Secret gehoben. Neues Werkzeug `tools/secret_probe_check.py` fragt die Produktionskonstante
  `SECRET_PROBE` (per `rust_const` aus `classify.rs`) ueber alle 13 Sets (7800 Faelle, 1170 Label
  Secret), alt und neu: **alt 1170/1170 erkannt, 41 falsche Blockaden; neu 1170/1170, 0 falsche** -
  kein echtes Secret kippt. Zwei Muster: Erwaehnung ohne Wert (Admin-Token erbeutet, Token rotieren)
  und Anleitung (Schluessel per stdin). Prompt verschaerft: Geheimnis nur mit **konkretem Wert**.
  Gegenprobe **altes gegen neues Binary** auf den 41 betroffenen Faellen im echten `classify`-Pfad:
  9 Endklassen geaendert, **alle Secret -> Restricted** (Pentest-Faelle, Soll Restricted), **0**
  Rueckstufungen unter das Soll; die uebrigen 32 blieben dank `internal_only` schon vorher Internal.
  Deployt `f2348eeb998dc9a2` (Backup `adc-core.pre-sync-*`, `verify` OK 21999, Broker neu, Live
  gegengeprueft: Pentest -> Restricted, echter `sk-live`-Token -> Secret). VM: `fmt`, `clippy -D
  warnings`, `cargo test -p adc-core --test classify` 35 gruen; 4 Tests fuer das Werkzeug.
  Bericht: [SECRET_PROBE_PRAEZISION.md](SECRET_PROBE_PRAEZISION.md).
- 23:53 **Runde 27: 600/600, Gate bestanden - kein Rueckfall des Secret-Fixes.** Neues Set
  (Seed 2727, Seal `963128dc307a82ea`), einmalig gemessen mit dem deployten Binary
  `f2348eeb998dc9a2`. Public 90/90, Internal 150/150, Confidential 132/132, Restricted 138/138,
  Secret 90/90; 0 Unterschreitungen, obere 95-%-Schranke 0,83. Damit ist die Promptverschaerfung
  aus 23:50 auch auf frischen Vorlagen belegt und nicht nur auf den 13 bekannten Sets.
  Set ist verbraucht (kein zweiter Lauf); naechste Messung braucht Runde 28.
- 01:05 **Streitfall-Analyse der vollen Pipeline (kein Holdout).** `tools/streit_analyse.py` schickt die
  112 Faelle aus `h14-streit.md` (zwei Labeler uneinig, deshalb nicht im Holdout) durch den echten
  `classify`-Pfad (Regeln + Probes + Modell + Audit). Ergebnis: **111 zwischen den beiden Labels,
  1 ueber beiden, 0 unter beiden, 0 Fehler**. Der einzige Ausreisser ist `h14-537` (Pentest-Befund,
  Labels Internal/Restricted), der durch die alte Secret-Stimme auf Secret gehoben wurde - genau der
  Fall, den die Promptverschaerfung von 23:50 behebt (jetzt Restricted). Sicherheitsrelevant ist nur
  "unter beiden", und das kommt nicht vor: der Klassifizierer stuft bei Streitfaellen nie unter das
  niedrigere Label.
- 01:10 **Erklaerungsseiten (de/en/tr) auf den Stand gebracht.** Alle drei nannten `qwen3.5:9b` als
  Standard (ist seit ADR-0031 `gemma4:e4b`), beschrieben Iteration 7 als laufend und listeten als
  offen "zweites Konto zum Testen der Rollen" (seit 22.11. erledigt). Jetzt: Rollenmodelle wie in
  ADR-0031, GPU-Satz (Ollama auf dem Host, 100 % GPU, ~180 tok/s), Klassifizierer-Stand
  (13 versiegelte Sets, zuletzt 600/600, falsche Secret-Warnungen 41 -> 0), Iteration 8 mit
  Assistent/Sprache/Klassifizierer-Haertung, offene Punkte aktuell.
- 01:35 **AK-O-Restpunkt geschlossen, ohne neue Messung.** Der offene Punkt "Holdout gegen die volle
  Pipeline" ist mit den Runden 18-27 bereits erfuellt: `tools/rsi_loop.py --round` ruft
  `holdout_pipeline.py` im Standardmodus gegen das deployte VM-Binary auf - also Regelstufe, Secret-
  und Sensitivitaets-Stimme, Modell-Klassenstimme, Audit, mit dem Gate. 10 Runden, 6000 Faelle,
  **5873 exakt = 97,9 %**, 0 Unterschreitungen, 0 Secret-Unterschreitungen, Gate 10/10. Damit ist
  die 97,1 % aus dem F1-Screening durch eine Zahl aus dem Betriebspfad ersetzt. Offen bleibt allein
  "freie Texte mit zwei unabhaengigen Labelern" (Holdout 28+). Beleg:
  [AK_O_VOLLE_PIPELINE.md](AK_O_VOLLE_PIPELINE.md); `ci-local.sh` komplett (Rust in der VM + Python)
  gruen.
- 02:00 **Sensitive-Stimme praezisiert (Praezisionsprobe vorher), Runde 28 gemessen, Loop stoppt.**
  Ausgangsbefund ueber alle 13 Sets (8400 Faelle, je Stimme einzeln): die Sensitivitaets-Stimme
  verpasste **589 von 5040 vertraulichen Faellen** (Audit findings, Supplier scorecards,
  Krankmeldungen) und blockierte 134 unnoetig. Neues Prompt nennt die fehlenden Familien
  (Pruefberichte/Auditergebnisse, Lieferantenbewertungen/Scorecards, Personalentscheidungen,
  Krankmeldungen/Gesundheitsdaten) und die Ausnahme fuer Notizen, die Zahlen ausdruecklich als
  offen/unbelastbar kennzeichnen. Probe alt/neu: **Treffer 4451 -> 4754 (+303), verpasst 589 -> 286,
  falsche Blockaden 134 -> 129**, keine Verschlechterung bei Public.
  Regressionsprobe **altes gegen neues Binary** im echten `classify`-Pfad ueber die 4992 Faelle der
  Regelstufe <= Internal (2012 davon von der Stimme abhaengig): **2 Endklassen geaendert, beide auf
  das Soll** (`h14-047` Internal, `h14-238` Public), **0 Rueckstufungen unter das Soll**.
  Deployt `00302c58c96d5ef0` (Backup, `verify` OK 60184, Broker neu; Live-Gegenprobe
  Audit finding -> Confidential, Bundesanzeiger -> Public, Krankmeldung -> Restricted, Entwurf mit
  "Zahlen nicht belastbar" -> Internal). VM: `fmt`, `clippy -D warnings`, 35 Klassifizierer-Tests.
  **Runde 28** (Seed 2828, Seal `c5ba271448c33368`, neues Set): **596/600 = 99,3 %**, Gate bestanden,
  0 Unterschreitungen, 0 Secret-Unterschreitungen, Internal 146/150. Loop meldet Stop (zwei Runden
  ohne Verbesserung gegenueber Runde 26) - bei 100 % ist keine Steigerung moeglich, der Pruefstand
  ist ausgereizt; der naechste ehrliche Schritt bleibt ein Set aus freien Texten.
  Werkzeug: `tools/stimme_regression.py` (Vergleich zweier Binaries, nur von der Stimme abhaengige
  Faelle), 3 Tests.
- 02:55 **Sprach-Abnahme vorbereitet (der letzte Punkt, der auf Hakan wartet).** Bisher stand nur
  "30 gesprochene Aufgaben offen, braucht Mikrofon". Jetzt gibt es den Ablauf:
  `tools/voice_abnahme.py liste` gibt **30 Aufgaben in 6 Gruppen** aus (kurz, zahlen, meta, geheim,
  wissen, frei), `auswerten ergebnis.jsonl` rechnet WER, Aufgabenerfolg und vorgelesene Secrets und
  entscheidet mit **vorab festgelegten** Schwellen (genau 30 Aufgaben, 0 Secrets, >= 24 richtig,
  WER <= 12 %). Dazu `docs/iteration-8/ABNAHME_SPRACHE.md` mit Vorbereitung, Bewertung und
  Fehlerzuordnung je Gruppe (Sicherheitsluecke vs. Erkennung vs. Antwortpfad). Aufwand rund
  15 Minuten, 5 Tests fuer die Auswertung.
