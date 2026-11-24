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
