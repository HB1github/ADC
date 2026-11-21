# Abnahmeprotokoll Iteration 3 (Entwurf zur Abnahme durch Hakan)

Stand 2026-11-21, Branch `iteration-3` (von `iteration-2`, lokal committet, nicht gepusht). Messungen in der QEMU-VM `adc-vm` bzw. gegen Host-Ollama (`qwen3.5:9b`), nur Dummy-Daten. Gates (VM-Stand): `cargo fmt --check` ok, `clippy --workspace --all-targets -D warnings` ok, `cargo test --workspace` 52 passed / 0 failed, `cargo deny` ok.

## Akzeptanzkriterien

| AK | Kriterium | Status | Beleg |
|---|---|---|---|
| C | Klassifizierung auf versiegeltem Holdout 9 | **bestanden nach Option B** (Entscheid Hakan), Original-Wortlaut um 1 Fall verfehlt | KLASSIFIZIERUNG_ERGEBNIS_IT3.md: nie unter Soll 99,68 %, obere Schranke 1,51 %, Secret 0, Recall 95,8 %; 1 Unterschreitung (h9-147, Boersen-Ad-hoc) |
| H | Verdrahtung: Modellaufruf im Agentenpfad mit classify_decision + model_call, gleiche run_id, verify OK, Fehlerfall fail-closed | **erfuellt (advisory)** | `adc-core classify`, `adc_ollama_agent.py`; E2E in VM 8 Eintraege je Lauf, verify OK; echte Paperclip-Laeufe in der Ansicht. Grenze: Fehlerfall im Python-Pfad (-> Restricted) nicht automatisiert getestet; Modus advisory (erfasst, blockiert nicht, alle Laeufe T0). |
| H2 | Mensch sieht Laeufe, Klasse/Tier/Modell, verify-Status im Paperclip-UI | **erfuellt** (Stufe 1, nur lesend) | Plugin `apps/paperclip-plugin-adc`; Screenshots `docs/iteration-3/screenshots/` (Hakan, Browser auf Host); Menuepunkt/Styling danach nachgebessert, kein erneuter Screenshot |
| I | Paperclip-Haertung: Sign-up zu, Zwei-Mitglieder-Test, Skill-Allowlist | **teilweise** | SPIKE_ERGEBNISSE.md (Iteration 3): Zwei-Mitglieder bestanden, Sign-up 400 nach Config; Skill-Policy deny gesetzt, Agent-Auswertung nicht getestet; MFA fehlt weiter |
| J | ADR-0024 mit Messwerten Podman/bwrap/Docker | **teilweise** | bwrap/Docker gemessen (Iteration 2); Podman wartet auf H4 (Installation) |
| K | CI mit ruff, pytest, mmdc, gitleaks, deny/audit | **Trockenlauf** | ci.yml erweitert, YAML geprueft; realer Lauf braucht Push-Freigabe H7; 9 bekannte ruff-Stilfunde koennen Job rot machen |
| G | Keine Schwelle nachtraeglich veraendert; Verfehlungen offen | **mit Offenlegung** | Kennzahl AK-C auf Hakans Beschluss (Option B) ergaenzt; Original-Wortlaut zusaetzlich berichtet und als um 1 Fall verfehlt vermerkt |

Nicht gestartet: **WP3 Kostenreduktion** (Internal 99 % und Public 44 % hochgestuft; braucht Bestaetigung des dritten Kostengates), **WP6 Podman/microVM** (H4), reale CI (H7), **WP8 Egress erzwingen** (Entscheidung offen; Messung ruhig: Exit 0).
Regression Iteration 2: AK-A/B (verify nach Aenderungen OK, Tests gruen), AK-D/F unveraendert.

## Was ein Mensch jetzt kann / noch nicht kann

Kann: im Paperclip-UI (Widget + Seite `/<prefix>/adc`) Audit-Kette, Laeufe mit Klasse/Tier/Modell/Grund, Klassifizierungs-Statistik und letzte Eintraege einsehen (nur lesend).
Kann noch nicht: Freigaben (HITL-Inbox) und Steuerung (Pause/Stop/Budget) im UI - Stufe 2 (Iteration 4, `DASHBOARD_KONZEPT.md`); Aufruf-Blockade durch Klassifizierung (advisory).

## Offene Punkte / Entscheidungen fuer Hakan

1. Drittes Kostengate (Internal exakt >= 60 %) bestaetigen, damit WP3 starten kann; ohne WP3 sind Cloud-Tiers nicht freigebbar.
2. H4 Podman-Installation, H7 Push/CI, Egress erzwingen oder ueberwachen.
3. Aus Iteration 2 weiter offen: PR #1 mergen, iteration-1/2/3 pushen, HITL-Test mit eigenem Key (H6), Erstanker, Key-Rotation, ADR-0023/0024 formal, Lizenz-Restpunkte.
4. Paperclip: `disableSignUp=true` in der produktiven Instanz setzen, Skill-Policy mit Agent testen, MFA-Luecke.
5. Boersen-/Ad-hoc-Wortschatz (h9-147) und Margen-/Kostenkontext als bekannte Klassifizierer-Luecken; zweite Modellstimme deckt Secret ab, nicht diese Faelle.
6. Iteration 4 (Vorschlag): HITL-Inbox + Steuerung (Stufe 2) mit signierten Freigaben (H6), Klassifizierung im Enforce-Modus, Kostenreduktion, Credential-Broker.

## Empfehlung zu ADR-0001

ADR-0001 bleibt `proposed`. Audit, Router, Klassifizierung (AK-C nach Option B), Tenant-Isolation und die lesende Ansicht tragen die Richtung Paperclip + `adc-core`. Vor `accepted`: Skill-Allowlist-Test mit Agent, Isolationsentscheid (ADR-0024 inkl. Podman), HITL-Stufe 2. Entscheidung bleibt bei Hakan.
