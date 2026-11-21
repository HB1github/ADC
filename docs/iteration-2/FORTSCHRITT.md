# Fortschritt Iteration 2

Start 2026-11-21, Branch `iteration-2`. Freigabe: H4 ja, Audit-Anker in Git.

## WP7 Lizenzbewertung (2026-11-21)
- `docs/iteration-2/LIZENZEN.md`: 11 Pakete + MPL/LGPL/EPL einzeln bewertet (nur Lesen in VM `~/paperclip`, kein Netz). Fazit: intern vertretbar, nur `process`-Adapter; Anthropic-/Cursor-/Copilot-/opencode-Adapter aus, nicht weitergeben.
- Offen: opencode-/cursor-Plattformpakete ohne LICENSE, claude-agent-sdk 0.3.328 Herkunft, juristische MPL/LGPL-Bewertung (Hakan/Jurist).

## WP1 Agenten-Audit AK8 (2026-11-21, VM ~/adc-wp1)
`infrastructure/vm/adc_audited_run.py` (+ `test_audited_run.py`, Agent gibt jetzt response_sha256/data_class/tier aus, README) schreibt run_start/model_call/run_end|run_failed in die signierte Kette; kein Rust geaendert.
Tests 3/3 ok (>=3 Eintraege + verify 0, Fehlerlauf, Manipulation -> verify 1); echter qwen3.5:4b-Lauf: 3 Eintraege verify 0; rollback-test snapshot/Lauf/restore -> RESTORE PASS, verify 0 (3 Eintraege).
Offen: Paperclip-Agent-Config (command auf Wrapper umstellen) nicht angepasst; Schluessel in Produktion = H6.

## WP2 Audit-Anker AK-B (2026-11-21, VM ~/adc-wp2)
Neu `audit/anchor.rs`, Subcommand `adc-core anchor` und `verify --anchors` (signierter Checkpoint n/Kopf-Hash/ts, Praefix adc-anchor-v1, JSON-Lines in SECURITY/anchors/); Tests `tests/audit_anchor.rs` 8/8; Doku crypto-notes.md + SECURITY/anchors/README.md.
Gates: fmt (eigene Dateien), clippy -D warnings, cargo test --workspace gruen, cargo deny ok. Offen: Einchecken der Anker-Datei/Erstanker durch Hakan-Key (HITL); lokale Kuerzung der Anker-Datei nur via Git-Historie erkennbar.

## WP4 Tooling-Gates AK-D (2026-11-21, VM ~/adc-wp4)
ruff/pytest/pip-audit/gitleaks/mmdc/cargo-Gates real ausgefuehrt, Ergebnisse in TOOLING_GATES.md; gitleaks 13 Commits sauber, cargo fmt/clippy/test(37)/deny/audit gruen, pytest 16 ok, Lintfixes in 7 Python-Dateien (27 auf 9 Funde).
Offen: pip-audit nur auf Host (VM ohne Netz-Erlaubnis/ensurepip), EXE001/SIM115/BLE001 unveraendert; VM-Egress ist netzseitig offen (Befund an Hakan).

## WP3 Klassifizierung AK-C (2026-11-21, VM ~/adc-wp3)
`router/classify.rs` (Regeln zuerst, 9b-Vorfilter nur anhebend, Fehler/Unsicherheit/Injection >= Restricted, T0, Audit `classify_decision`), `tests/classify.rs` (10 Tests), `cases_classify_v2.jsonl` (188 Faelle, 62 Grenzfaelle, DE/EN); client.rs temperature=0.
9b: Recall exakt 120/123 = 97,6 %, 0 Fehlrouting nach unten (188 Faelle); Gates fmt/clippy/test/deny/audit ok, gitleaks nicht in VM. Ergebnis: `docs/iteration-2/KLASSIFIZIERUNG_ERGEBNIS.md`.
Offen: Regeln nach Erstmessung nachgeschaerft (Fallset nicht unabhaengig, Holdout noetig); `classify` nicht in `Router::route` verdrahtet.

## WP3b Holdout-Klassifizierung (2026-11-21, VM ~/adc-wp3b)
`tests/benchmark/cases_classify_holdout.jsonl` (118 blind erstellte Faelle, 53 Grenzfaelle, DE/EN); 9b unveraendert: Recall exakt 74/77 = 96,1 % (bestanden), aber 2 Fehlrouting nach unten (h-068 M&A, h-080 Umsatzprognose; Restricted -> Confidential) = Schwelle 0 verfehlt.
Nichts nachgeschaerft; Rohdaten `docs/iteration-2/raw/classify_holdout_*.json`, Abschnitt "Holdout" in KLASSIFIZIERUNG_ERGEBNIS.md. Offen: Entscheidung ueber Regelanpassung + neues Holdout (Hakan).

## WP3c Option B + Regelhaertung (2026-11-21, VM ~/adc-wp3c)
Dummy-Secret-Formate per Platzhalter (Loader in `tests/classify.rs`, `ollama_bench.py`), Hook/gitleaks unangetastet; Insider-/Marktinformations-Begriffsfamilie -> mind. Restricted (Test rot->gruen). v2 120/123, 0 nach unten, v1/v2 Vorhersagen identisch; fmt/clippy/test --workspace/deny gruen.
Holdout 1 ist verbraucht (2 Faelle greifen jetzt, kein Erfolgsbeleg), neues Holdout noetig.

## WP1b Paperclip-Agenten auf Audit-Wrapper (2026-11-21, VM ~/adc-wp1b)
`research`/`qm` per API (`PATCH /api/agents/{id}`) auf `adc_audited_run.py` umgestellt; echte Paperclip-Laeufe `1723e630…` / `9be5dee5…` succeeded, `adc-core verify` Exit 0 mit 6 Eintraegen (je 3, run_id == Paperclip-Run-ID); Backup (Tar sha256 `d7400f47…`) + Rollback per Config-PATCH verifiziert.
Egress vorher/nachher sauber; waehrend der Laeufe 2 unattribuierte :443-Treffer zwischen den Laeufen (vermutlich parallele VM-Arbeit), Details in `infrastructure/vm/README.md`. Offen: Produktivschluessel H6, Wiederholung in ruhiger VM.

## WP3d Holdout 2 (2026-11-21, VM ~/adc-wp3c)
165 blind erstellte Faelle, 9b unveraendert: Recall exakt 84/111 = 75,7 %, 8 Fehlrouting nach unten -> beide Schwellen verfehlt, AK-C offen. Details/Optionen in KLASSIFIZIERUNG_ERGEBNIS.md; Entscheidung Hakan noetig.

## WP3e Holdout 3/4 (2026-11-21)
Holdout 3: 86,6 %, 8 nach unten -> Begriffsfamilien + Prompt; Holdout 4 (blind): 79,8 %, 7 nach unten. AK-C weiterhin offen; Hauptursache undefinierte Grenze Confidential/Restricted (Entscheidung Hakan), siehe KLASSIFIZIERUNG_ERGEBNIS.md.

## WP6 Isolations-ADR-Entwurf (2026-11-21)
`DECISIONS/ADR-0024-agent-isolation-and-credential-broker.md` (proposed): Messung in VM bwrap 2-3 ms / Docker gehaertet 124-184 ms, Netz none + read-only + uid 65534 bestaetigt; Podman/microVM nicht gemessen; Broker-Entwurf. Gestufte Isolation vorgeschlagen.

## WP5 Spike 3 Rest (2026-11-21)
Wegwerf-Instanz in VM: Nicht-Mitglied-Zugriff auf 2 Firmen durchgehend 403, Host-Header 403; Befunde: Sign-up offen, Bootstrap-Claim durch erste Session, keine MFA, Skill-Policy default allow. Details in docs/iteration-1/SPIKE_ERGEBNISSE.md. Empfehlung: disableSignUp=true, Skill-Policy deny+Allowlist.

## WP3f ADR-0025 umgesetzt + Holdout 5 (2026-11-21)
Regeln/Prompt nach ADR-0025; Holdout 5 (201, blind): Recall 91,7 %, 1 nach unten (Pentest-Befund). Holdout 4 von 79,8 % auf 87,5 %, nach unten 7 -> 1. AK-C knapp verfehlt; Details/Offenes in KLASSIFIZIERUNG_ERGEBNIS.md.

## WP3g Relabeling, Verdrahtung, Holdout 6 (2026-11-21)
ADR-0025 accepted; Altsets relabelt (81/801, label_v1 erhalten); `generate_classified`/`embed_classified` in Router; Pentest-Regel; Gate-Skript. Holdout 6 (sealed, 367): Sicherheits 99,55 %, obere Schranke 2,11 %, 1 Secret-Fall (Fallfehler im Set); Qualitaet ok (Recall 96,4 %). AK-C formal knapp verfehlt; Holdout 7 empfohlen. Kosten: Internal 61/73 auf Confidential angehoben.

## WP3h Holdout 7 (2026-11-21)
Sealed Holdout 7 (356): Sicherheits-Gate NICHT bestanden (5 Secret-Unterschreitungen, Wortschatzluecke Login/Zugang/WLAN/Test-Account). Nachbesserung (Schluesselwoerter + wertbasierte Passwortform), Neumessung alle Sets 0 Secret-Unterschreitung ausser h6-240 (Fallfehler). Holdout 8 fuer Abnahme noetig.

## WP3i Holdout 8 und WP9 Abnahmeprotokoll (2026-11-21)
Holdout 8 (432, sealed, Abnahmelauf): nie unter Soll 99,24 %, Schranke 2,37 %, 1 Secret (Mehrwort-Passphrase) -> AK-C nicht erfuellt. `ABNAHMEPROTOKOLL.md` als Entwurf (AK A/B erfuellt, D/F mit Vorbehalt, E teilweise, C nicht, G mit Offenlegung).
