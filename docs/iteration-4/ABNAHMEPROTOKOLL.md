# Abnahmeprotokoll Iteration 4 (Entwurf zur Abnahme durch Hakan)

Stand 2026-11-21, Branch `iteration-4` (von `iteration-3`). Messungen in der QEMU-VM `adc-vm` bzw. gegen Host-Ollama (`qwen3.5:9b`), nur Dummy-Daten.

## Akzeptanzkriterien

| AK | Kriterium | Status | Beleg |
|---|---|---|---|
| L | Inbox: Freigabe nur mit gueltigem signiertem Token, Entscheidungen in der Kette | **erfuellt** (manueller Browser-Test durch Hakan 2026-11-21: Aktivieren mit Demo-Token, `hitl_approved` + `control_action resume`, verify OK; Screenshots `screenshots/`) | `infrastructure/vm/test_inbox_e2e.py` 24/24 PASS gegen echte Paperclip-Instanz (ungueltig/abgelaufen/Replay/Fremdsignatur/Fehlhash abgelehnt, Selbstfreigabe abgelehnt, verify OK); Screenshot Agentenansicht vorhanden |
| M | Steuerung: Pause/Fortsetzen/Kill-Switch, nur Board-User, Begruendung, `control_action` signiert | **teilweise** (Pause und Fortsetzen per Agentenansicht `/ADC/adc-agents` von Hakan im Browser getestet, verify OK 67 Eintraege) | E2E (Pause/Resume/Kill-Switch wirken, Audit verify OK); Budget setzen nicht umgesetzt (SDK bietet es nicht) |
| N | Enforce im Agentenpfad | **erfuellt** | `blocked_secret`, fail-closed (`classify_unavailable`), `test_agent_enforce.py` 4/4, Rust-Tests, E2E in VM |
| O | Klassifizierung sealed Holdout | **NICHT erfuellt** | Holdout 12 (`HOLDOUT12_SEAL.md`, Hash vorab `8a05e3a`): nie unter Soll 98,61 % (< 99), Schranke 2,60 % (> 2), Secret-Unterschreitung 2 (> 0); Kosten Internal exakt 89,0 % ok; Qualitaet ok. Holdout 11 verworfen (Zweitlabel nicht unabhaengig). Wiederholung nach Regelnachbesserung auf Holdout 13 (`HOLDOUT13_SEAL.md`, 905 Faelle): 98,01 % / Schranke 3,28 % / Secret 0 - Gate wieder verfehlt, Kosten 81,2 % ok. Details `KLASSIFIZIERUNG_ERGEBNIS_IT4.md` |
| P | Broker | **erfuellt (Prototyp)** | `tests/broker.rs`, `test_broker_container.sh` PASS (Podman rootless, `--network none`, Credential nie im Container) |
| Q | Haertung | **teilweise** | Sign-up zu (Test 400), Skill-Policy mit Agent getestet (Legacy-Grants umgehen Default-Deny, Deny-Regeln wirken), `adc_anchor.sh` getestet, ADR-0026 (MFA-Kompensation, proposed); [OFFEN] Erstanker mit Hakans Key |
| G | Keine Schwelle nachtraeglich veraendert | **erfuellt** | Schwellen unveraendert, Verfehlung offen berichtet, Messung nicht wiederholt |

## Gates
- Host/VM (2026-11-21): `cargo clippy --workspace --all-targets -D warnings` ok; `cargo test --workspace` alle Ergebnisse ok; `cargo fmt --check` zunaechst rot (broker.rs, tests/broker.rs), mit `cargo fmt` behoben; `ruff check` zunaechst 3 Funde in `test_inbox_e2e.py`, behoben (ruff clean).
- CI auf `iteration-4` beim letzten Push **rot** (cargo fmt, ruff) - die Korrekturen liegen lokal, **nicht committet/gepusht** (Hakan-Entscheidung); G15 (CI gruen vor Abnahme) daher noch offen.
- Secret-Scan (CI) auf dem letzten Push gruen.

## Bedienbarkeit
Passkey (ADR-0027, accepted) umgesetzt und von Hakan 2026-11-21 mit Handy-Passkey getestet: Registrierung (`passkey_registered`), Aktivieren mit `hitl_approved` (`method: passkey`) + `control_action resume`, verify OK (71 Eintraege). Software-Authenticator-Tests 18/18 (`apps/paperclip-plugin-adc/test/`). Gefundene Schwaeche behoben (Begruendung vor der Passkey-Abfrage pruefen).
Hakan 2026-11-21: Token-Ablauf per Terminal zu kompliziert. Gebrauchsanweisung `docs/GEBRAUCHSANWEISUNG.md`, Vereinfachungskonzept `VEREINFACHUNG_KONZEPT.md` (Passkey, Stufen, Startskript) zur Entscheidung.

## [OFFEN]
- AK-O: **Entschieden (Hakan, 2026-11-23): Verfehlung akzeptiert.** Holdout 12 und 13 verfehlten das Sicherheits-Gate (H13: 98,01 % statt 99 %, Secret 0), Messungen und Schwellen bleiben unveraendert (`KLASSIFIZIERUNG_ERGEBNIS_IT4.md`). Keine weitere Stichwort-Nachbesserung (Overfitting). Betrieb nur mit zusaetzlicher Absicherung (Mensch bei Grenzfaellen); ein neuer Ansatz braeuchte ein neues sealed Holdout 14.
- Screenshots der Ansichten `/ADC/adc-decisions`, `/ADC/adc-control` (UI-Test durch Hakan); Budget setzen; Batch-Freigabe/Eskalation; Passkey-Signatur (ADR noetig).
- H6: **Erstanker erledigt (Hakan, 2026-11-23):** Anker n=83 mit dem Anker-Schluessel (`hakan_anchor`), `adc-core verify ... --anchors ... --anchor-pubkey-file`: `OK: 83 entries verified, 2 anchors verified`; Schluessel nur kurz im RAM der VM, danach per `shred` entfernt. HITL-Test per Passkey belegt (Rollentest 2026-11-22, `hitl_approved` method passkey). Key-Rotation: neue OpenRouter- und Linear-Schluessel gesetzt (Hakan, 2026-11-23, Dateien 0600); Widerruf der alten Schluessel in den Webkonsolen durch Hakan zu bestaetigen. Offen: HITL-Test per Terminal-Token (Notfallweg). OpenRouter-Observability bewusst nicht verbunden (Prompts an Dritte).
- ADR-0023/0024 formal `accepted`? Entscheidungsvorlagen: ADR-0023 (typsicheres Entscheidungsmodell) und ADR-0024 (Isolation/Broker, rootless Podman) sind durch Tests gestuetzt, Annahme bei Hakan; ADR-0026 (MFA-Kompensation) neu.
- PRs iteration-0..4: Entwurf `PR_ENTWUERFE.md`, Erstellung/Merge nur nach Hakans Wort.

## Empfehlung zu ADR-0001
Bleibt `proposed`. Audit, Router, Enforce, Broker-Prototyp, Inbox/Steuerung tragen Paperclip + `adc-core`. Vor `accepted`: Sicherheits-Gate auf neuem Holdout bestehen (AK-O), Erstanker/HITL-Test mit Hakans Key, MFA-Entscheid (ADR-0026). Entscheidung bleibt bei Hakan.
