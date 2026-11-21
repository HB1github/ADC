# Abnahmeprotokoll Iteration 3 (Entwurf zur Abnahme durch Hakan)

Stand 2026-11-21, Branch `iteration-3` (von `iteration-2`, lokal committet, nicht gepusht). Messungen in der QEMU-VM `adc-vm` bzw. gegen Host-Ollama (`qwen3.5:9b`), nur Dummy-Daten. Gates (VM-Stand): `cargo fmt --check` ok, `clippy --workspace --all-targets -D warnings` ok, `cargo test --workspace` 52 passed / 0 failed, `cargo deny` ok.

## Akzeptanzkriterien

| AK | Kriterium | Status | Beleg |
|---|---|---|---|
| C | Klassifizierung auf versiegeltem Holdout 9 | **bestanden nach Option B** (Entscheid Hakan), Original-Wortlaut um 1 Fall verfehlt | KLASSIFIZIERUNG_ERGEBNIS_IT3.md: nie unter Soll 99,68 %, obere Schranke 1,51 %, Secret 0, Recall 95,8 %; 1 Unterschreitung (h9-147, Boersen-Ad-hoc) |
| H | Verdrahtung: Modellaufruf im Agentenpfad mit classify_decision + model_call, gleiche run_id, verify OK, Fehlerfall fail-closed | **erfuellt (advisory)** | `adc-core classify`, `adc_ollama_agent.py`; E2E in VM 8 Eintraege je Lauf, verify OK; echte Paperclip-Laeufe in der Ansicht. Grenze: Fehlerfall im Python-Pfad (-> Restricted) nicht automatisiert getestet; Modus advisory (erfasst, blockiert nicht, alle Laeufe T0). |
| H2 | Mensch sieht Laeufe, Klasse/Tier/Modell, verify-Status im Paperclip-UI | **erfuellt** (Stufe 1, nur lesend) | Plugin `apps/paperclip-plugin-adc`; Screenshots `docs/iteration-3/screenshots/` (Hakan, Browser auf Host); Menuepunkt/Styling danach nachgebessert, kein erneuter Screenshot |
| I | Paperclip-Haertung: Sign-up zu, Zwei-Mitglieder-Test, Skill-Allowlist | **teilweise** | SPIKE_ERGEBNISSE.md (Iteration 3): Zwei-Mitglieder bestanden, Sign-up 400 nach Config; Skill-Policy deny gesetzt, Agent-Auswertung nicht getestet; MFA fehlt weiter |
| J | ADR-0024 mit Messwerten Podman/bwrap/Docker | **weitgehend erfuellt** | Podman 5.4.2 rootless gemessen (58-96 ms), bwrap/Docker aus Iteration 2; microVM nicht gemessen (begruendet) |
| K | CI mit ruff, pytest, mmdc, gitleaks, deny/audit | **erfuellt (realer Lauf)** | GitHub Actions auf `iteration-3` (Run 44905952385): rust, deps, schemas, python (ruff + pytest), mermaid, secret-scan alle gruen; die 10 ruff-Stilfunde wurden behoben (Exec-Bits, Context-Manager, engere excepts) |
| G | Keine Schwelle nachtraeglich veraendert; Verfehlungen offen | **mit Offenlegung** | Kennzahl AK-C auf Hakans Beschluss (Option B) ergaenzt; Original-Wortlaut zusaetzlich berichtet und als um 1 Fall verfehlt vermerkt |

Nachtrag (Freigaben Hakan 2026-11-21: Kostengate, H4, H7, Egress erzwingen):
- **WP3 Kostenreduktion: erfuellt.** Sensitivitaets-Stimme statt Boden; Holdout 10 (sealed): Sicherheits-Gate bestanden (99,52 %, Schranke 1,49 %, Secret 0), Qualitaet ok, Kostengate Internal exakt 81,7 % (>= 60 %), Gesamtgenauigkeit 89,5 % (vorher 68,5 %). Offen: Boersen-/kursrelevant-Luecke (h9-147, h10-160, h10-391), Secret-Ueberhebung ca. 4 %.
- **WP6 Podman:** installiert und gemessen (58-96 ms, rootless, Netz none), ADR-0024 aktualisiert; microVM nicht gemessen -> AK-J weitgehend erfuellt.
- **WP8 Egress erzwungen:** QEMU `restrict=on` + `guestfwd cmd:socat` (10.0.2.100:11434); pypi/github/debian aus der VM blockiert, parallele Ollama-Aufrufe und Paperclip-Agentenlaeufe mit classify ok, egress-check Exit 0; Snapshot `adc-it3-pre-egress-2026-11-21`.
- **Push/CI (H7): erledigt.** gitleaks fand 6 Test-Dummys in der Historie (Commit 787d3dd); Hakan hat Variante A freigegeben (`.gitleaksignore`, exakte Fingerprints); Branches `iteration-1/2/3` gepusht (nicht `main`, kein Merge, PR #1 unveraendert offen); reale CI gruen.
Regression Iteration 2: AK-A/B (verify nach Aenderungen OK, Tests gruen), AK-D/F unveraendert.

## Was ein Mensch jetzt kann / noch nicht kann

Kann: im Paperclip-UI (Widget + Seite `/<prefix>/adc`) Audit-Kette, Laeufe mit Klasse/Tier/Modell/Grund, Klassifizierungs-Statistik und letzte Eintraege einsehen (nur lesend).
Kann noch nicht: Freigaben (HITL-Inbox) und Steuerung (Pause/Stop/Budget) im UI - Stufe 2 (Iteration 4, `DASHBOARD_KONZEPT.md`); Aufruf-Blockade durch Klassifizierung (advisory).

## Offene Punkte / Entscheidungen fuer Hakan

1. (erledigt: Kostengate, Podman, Egress erzwungen, Push iteration-1/2/3, reale CI gruen.) Offen aus diesem Block: PR-Erstellung/Merge (iteration-0 PR #1, iteration-1/2/3) nur auf Hakans Wort.
3. Aus Iteration 2 weiter offen: PR #1 mergen, iteration-1/2/3 pushen, HITL-Test mit eigenem Key (H6), Erstanker, Key-Rotation, ADR-0023/0024 formal, Lizenz-Restpunkte.
4. Paperclip: `disableSignUp=true` in der produktiven Instanz setzen, Skill-Policy mit Agent testen, MFA-Luecke.
5. Boersen-/Ad-hoc-Wortschatz (h9-147) und Margen-/Kostenkontext als bekannte Klassifizierer-Luecken; zweite Modellstimme deckt Secret ab, nicht diese Faelle.
6. Iteration 4 (Vorschlag): HITL-Inbox + Steuerung (Stufe 2) mit signierten Freigaben (H6), Klassifizierung im Enforce-Modus, Kostenreduktion, Credential-Broker.

## Empfehlung zu ADR-0001

ADR-0001 bleibt `proposed`. Audit, Router, Klassifizierung (AK-C nach Option B), Tenant-Isolation und die lesende Ansicht tragen die Richtung Paperclip + `adc-core`. Vor `accepted`: Skill-Allowlist-Test mit Agent, Isolationsentscheid (ADR-0024 inkl. Podman), HITL-Stufe 2. Entscheidung bleibt bei Hakan.
