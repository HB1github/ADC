# Fortschritt Iteration 3

Start 2026-11-21, Branch `iteration-3` (von `iteration-2`). Freigabe: Iteration 3 gesamt; H4/H7/Egress/Kostengate offen (BLOCKER.md).

## WP1 Secret-Erkennung, zweite Modellstimme (2026-11-21)
`secret_probe` (gezielte Ja/Nein-Frage, hebt nur an) ergaenzt; Dev-Sets (v2, Holdout 1-8) 0 Secret-Unterschreitung, h8-281 behoben, Secret-Ueberhebung +1-2 je Set; fmt/clippy/Tests gruen (`5ae2431`..`18b67d6`).

## WP2 Sealed Holdout 9 (2026-11-21)
507 Faelle, Hash `HOLDOUT9_SEAL.md` vor Messung, einmalige Messung; Option-B-Sicherheits-Gate bestanden (99,68 %, Schranke 1,51 %, Secret 0), Original-AK-C nicht (1 Unterschreitung); Kosten sehr hoch (Internal 108/109 angehoben). Details KLASSIFIZIERUNG_ERGEBNIS_IT3.md.

## WP4 Verdrahtung (advisory) und WP4b Audit-Ansicht (2026-11-21)
`adc-core classify` (JSON, Audit `classify_decision` mit run_id) + Agent `adc_ollama_agent.py` klassifiziert den echten Prompt (fail-closed Restricted); E2E in VM: 8 Eintraege je Lauf, `verify` OK. `adc-core audit-export` (nur lesend: verify/Anker + letzte Eintraege als JSON). Paperclip-Plugin `apps/paperclip-plugin-adc` (Seite `/<prefix>/adc` + Dashboard-Widget): in WP6-Instanz installiert (Status ready), Daten ueber API belegt (24 Eintraege, verify OK, 3 Laeufe mit Klasse/Tier/Modell). Offen: visueller Screenshot-Beleg/Browsertest durch Hakan, Plugin-Konfig nur per Instanz-Config (Worker erbt keine Server-Umgebung), Stufe 2 (HITL-Inbox/Steuerung).

## AK-H2 Beleg (2026-11-21)
Hakan hat die Ansicht im Browser getestet (Host, SSH-Tunnel): Dashboard-Widget und Seite `/ADC/adc` rendern, Audit-Kette "verifiziert, 24 Eintraege", 3 Laeufe mit Klasse/Tier/Modell/Grund, letzte Eintraege; Screenshots `docs/iteration-3/screenshots/`. Auffaelligkeiten: alle Laeufe Confidential (`unmarked_floor`, Kostenproblem WP3); Daten stammen aus der E2E-Test-DB, nicht aus Paperclip-Laeufen; kein Sidebar-Eintrag; schlichtes Styling.

## WP5 Paperclip-Haertung, WP8 Egress (2026-11-21)
Zwei-Mitglieder-Test bestanden, Sign-up per Config geschlossen (400), Skill-Policy deny gesetzt (Agent-Auswertung ungetestet); Details SPIKE_ERGEBNISSE.md. Egress 100 s ruhig: Exit 0, :443-Treffer nicht reproduziert. Plugin-Update (Menuepunkt, Styling) und echte Paperclip-Laeufe in der Ansicht (Audit-DB `adc-wp1b`, Agenten nutzen neuen Wrapper mit classify).

## WP7 CI (Trockenlauf, 2026-11-21)
`.github/workflows/ci.yml` um Jobs `python` (ruff 0.17.6, pytest 9.2.0) und `mermaid` (mmdc via npx, Mermaid-Bloecke in Markdown) erweitert; gitleaks laeuft bereits in `secret-scan.yml`, cargo deny im Job `deps`. YAML-Syntax in der VM geprueft. Realer CI-Lauf nur nach Push-Freigabe H7 (offen); bekannte 9 ruff-Stilfunde (TOOLING_GATES.md) koennen den Job rot machen und sind vorher zu bereinigen oder per Konfig zu behandeln.

## WP6 Isolation (2026-11-21, H4 freigegeben)
Podman 5.4.2 rootless in der VM installiert (apt) und gemessen: 58-96 ms Start (Docker 119-136 ms, bwrap 2 ms), Netz none, read-only, uid 65534, CapEff 0, NoNewPrivs; ADR-0024 aktualisiert (Empfehlung: Podman als Standardstufe). microVM nicht gemessen (begruendet).

## WP8 Egress erzwungen (2026-11-21, Hakan: erzwingen)
Snapshot `adc-it3-pre-egress-2026-11-21`; VM mit `restrict=on` + `guestfwd cmd:socat` (10.0.2.100:11434). Code/Agent/egress-check auf 10.0.2.100 umgestellt, 52 Tests gruen (offline), Paperclip-Agentenlaeufe mit classify unter erzwungenem Egress OK (verify 62 Eintraege), egress-check 90 s Exit 0, pypi/github/debian blockiert. Lehre: `guestfwd tcp:` nur eine Verbindung -> `cmd:socat`. Details infrastructure/vm/README.md.

## WP3 Kostenreduktion (2026-11-21, Kostengate bestaetigt)
Sensitivitaets-Stimme ersetzt unmarked_floor; Holdout 10 (sealed, 751 uebereinstimmend): Sicherheits-Gate bestanden (99,52 %, Schranke 1,49 %, Secret 0), Internal exakt 81,7 %, Gesamtgenauigkeit 89,5 %. Details KLASSIFIZIERUNG_ERGEBNIS_IT3.md.

## WP7 CI real + Push (2026-11-21, Hakan: A + H7)
`.gitleaksignore` (6 exakte Fingerprints, gitleaks 55 Commits: sauber), `iteration-1/2/3` nach origin gepusht; erste CI: python-Job rot (10 ruff-Stilfunde), behoben, zweite CI auf `iteration-3` (Run 44905952385) komplett gruen (rust, deps, schemas, python, mermaid, secret-scan).
