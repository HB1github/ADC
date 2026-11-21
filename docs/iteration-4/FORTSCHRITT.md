# Fortschritt Iteration 4

Start 2026-11-21, Branch `iteration-4` (von `iteration-3`). Freigabe: Iteration 4 gesamt (1-6), Annahmen siehe BLOCKER.md.

## WP3 Klassifizierung enforce (2026-11-21)
`Router::generate_classified/embed_classified`: Secret im Text -> `blocked_secret` (nie an ein Modell, auch nicht lokal); Python-Agent: Enforce per Default (`ADC_CLASSIFY_ENFORCE=0` schaltet ab): Secret -> Exit 3 `blocked_secret`, keine Klassifizierung moeglich -> Exit 4 `classify_unavailable` (fail-closed), Klassifizierungsfehler -> Restricted; Wrapper schreibt `run_failed` mit `reason`. Tests: Rust (Secret auch bei T0 geblockt), `test_agent_enforce.py` 4/4, E2E in VM (Secret-Input: classify_decision rule_secret, run_failed blocked_secret, keine Ausgabe, verify OK). Kein Cloud-Tier aktiv; Confidential-Tier-Regeln unveraendert (T1+ Deny).

## WP5 Credential-Broker Prototyp (2026-11-21)
`adc-core broker` (Unix-Socket 0600, `src/broker.rs`): Tool-/Pfad-Allowlist, Datenklassen-Grenze je Tool, Credentials nur im Broker (Store ausserhalb des Repos), nur GET gegen konfigurierte Hosts, Antwortfilter (Credential und Secret-aehnliche Inhalte -> `[REDACTED]`), Audit `broker_call` nur mit Hashes (Pfad/Antwort). Rust-Test `tests/broker.rs` (Allowlist, Filter, Mock sieht Credential, abgelehnte Aufrufe erreichen den Dienst nicht, Audit ohne Klartext, verify OK). Container-Test `infrastructure/vm/test_broker_container.sh` (rootless Podman, `--network none`, `--read-only`, cap-drop ALL, Socket als einziger Kanal): PASS - Credential im Container weder in Antwort noch in env, Pfad-/Tool-Verstoesse abgelehnt, Container ohne Netz, 3 Eintraege verify OK. Grenzen: Prototyp, nur Mock-Dienst, sequentiell, kein Rate-Limit/TLS, Socket-Zugriff per Besitzer-uid (`--userns=keep-id`).

## WP1 HITL-Inbox + WP2 Steuerung (2026-11-21)
`adc-core hitl-request` (Anfrage mit Aktion/Klasse/Tier/Policy/Risiko, diff_hash). Plugin-Seiten `/ADC/adc-decisions` (Entscheidungen: Queue nach Risiko, Klartext-Aktion, Klasse/Tier/Policy/Kontext-Hash, Freigeben mit lokal signiertem Token / Ablehnen mit Begruendung, Fehlversuche, Verlauf) und `/ADC/adc-control` (Steuerung: Agenten pausieren/fortsetzen, Kill-Switch). Sicherheitsmodell: Schreiben nur fuer erlaubte Board-User-IDs (leer = gesperrt), Freigabe nur mit Token vom Approver-Key (Hakan; Server kennt nur den Public Key, Selbstfreigabe mit Server-/Agent-Key abgelehnt, Nonce einmalig), risikosenkende Aktionen (Ablehnen, Pause, Kill-Switch) ohne Token, risikoerhoehende (Freigabe, Fortsetzen) nur mit Token; jede Aktion signiert in der Kette (`hitl_request/approved/denied/rejected`, `control_action`), Begruendungspflicht. E2E `infrastructure/vm/test_inbox_e2e.py` gegen echte Paperclip-Instanz: 24/24 PASS (u. a. Muell-/Replay-/Fremdsignatur-/Fehlhash-/Ablauf-Token, nicht erlaubter Nutzer, Pause/Resume/Kill-Switch wirken, verify OK). Offen: Budget setzen (SDK bietet es nicht), Batch-Freigabe/Eskalation (Stufe 3), Screenshots/UI-Test durch Hakan, Signatur per Passkey (Variante B nicht umgesetzt).

## WP6 Produktiv-Haertung (2026-11-21)
Sign-up in der produktiven Instanz zu (Test 400), Skill-Policy mit Agent getestet (Befund: Legacy-Grants umgehen Default-Deny, explizite Deny-Regeln wirken; Policy aktiv), ADR-0026 (MFA-Kompensation, proposed), `adc_anchor.sh` (getestet, Erstanker H6 offen). Demo fuer Hakan: Plugin auf der echten Kette konfiguriert, 2 Demo-Anfragen (`demo-1` hoch, `demo-2` niedrig), Demo-Approver-Key in der VM (`~/adc-wp1b/run/demo-approver.key`, Wegwerf), `allowedUserIds` = Board-Nutzer.

## WP4 Klassifizierung (2026-11-21)
Holdout 11 verworfen (Zweitlabel 861/861 identisch, Unabhaengigkeit nicht belegt). Holdout 12 neu (831, Labels waehrend Zweitlabel nur in der VM, Kappa 0,988), versiegelt `8a05e3a`, eine Messung: Sicherheits-Gate NICHT bestanden (98,61 %, Schranke 2,60 %, Secret-Unterschreitung 2), Kosten ok (Internal exakt 89,0 %), Qualitaet ok. Details KLASSIFIZIERUNG_ERGEBNIS_IT4.md. Entscheidung Hakan: Nachbesserung + Holdout 13 oder Gate-Verfehlung dokumentieren (AK-O offen).

## Iteration 5 (Vorschlag)
Agentenansicht mit Karten/Tabelle und Aktivieren/Deaktivieren (Trinity-Vorbild), Run-Detail: `docs/iteration-4/AGENTENTABELLE_KONZEPT.md`; wird nach AK-O eingeschoben.

Holdout 13 (nach Regelnachbesserung, eine Messung): Sicherheits-Gate NICHT bestanden (98,01 %, Schranke 3,28 %), Secret 0, Kosten 81,2 % ok. AK-O offen, Entscheidung Hakan.

## Entscheidungen Hakan 2026-11-21 ("Freigabe fuer alle")
ADR-0027 (Passkey) angenommen, Umsetzung in Iteration 5; PRs #2-#5 (iteration-1..4, gestapelt auf #1) erstellt, Merge nur durch Hakan; AK-O bleibt offen und berichtet (Empfehlung Weg 2); H6 (echter Schluessel, Erstanker, Rotation) macht Hakan selbst, Agent liest/erzeugt keinen echten Schluessel.

## Passkey (ADR-0027, Iteration 5 Start)
Pruefprimitive `webauthn.ts` mit 10 Tests (Software-Authenticator: gueltig, falsche Challenge/Origin/rpId, fehlende UP/UV, fremder Schluessel, kein ES256) bestanden. Naechste Schritte: Worker-Aktionen (Challenge, Registrierung, Freigabe/Fortsetzen per Passkey), UI, Nonce-Ablage, Test mit Handy durch Hakan (Adresse localhost:3100, Chrome/Chromium).
