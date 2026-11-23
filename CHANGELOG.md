# Changelog

## Iteration 8 (gemergt, PR #9-#25)
- ADR-0031 Modellwahl je Rolle (`accepted`, Option B); Dauerlast `gemma4:e4b` 60 min (0 Fehler).
- Broker im Paperclip-Betrieb mit Rollenpruefung; neues `adc-core` und Index in der VM; Agenten research, qm, ceo, project_management.
- Host-Worker (`adc-worker`): Paperclip-Aufgaben im Browser, freie Sprache (lokaler Intent-Router), Nachrichten, Recherche-Bericht mit qm-Pruefung, Bitcoin/Gold (rechnerisch, Szenario-Bandbreite statt Vorhersage), Wetter, eigene Links, Anhaenge und Projektpfade, Folge- und Rueckfragen. Terminal: `adc-task`, `adc-research`, `adc-report`, `adc-news`.
- Klassifizierer: drei Fehlalarme von `rule_secret` ohne Schwaechung behoben (Regression 1.070 Faelle, Sweep 506 Zeilen).
- Erstanker gesetzt, Key-Rotation, Paperclip-Aufraeumen; PRs #7-#25.

## Iteration 7 (gemergt, PR #7/#8)
- Modellwahl je Rolle: Auswahlkriterien vorab festgelegt (`docs/iteration-7/AUSWAHLKRITERIEN.md`), Rollenrunden 1-3 (F2 Quellen, F4 Code, F5 Zahlen), 10 lokale Modelle, Cloud-Referenz (DeepSeek V4 Flash, Gemini 3.8 Flash, Kostendeckel).
- Bild-Pilot auf EVREN: synthetische Datensaetze v3-v8 (`tools/vision_dataset/`), Zero-Shot-Vision-Basis, Detektions- und Klassifizierungslaeufe, Test-Split lokal per ONNX, Gegenprobe mit realen frei lizenzierten Bildern. Ergebnis: Secret 1-7 % zu niedrig, keine Uebertragung auf reale Bilder; **ADR-0030: kein Bildmodell im Produkt**.
- ADR-0001 `accepted`; AK-O (Holdout 12/13) als Verfehlung akzeptiert; H6: Erstanker gesetzt (n=83), Key-Rotation, Passkey-Test Pausieren/Fortsetzen; Rollenmodell mit zweitem Konto getestet (viewer/operator), Testkonto entfernt.
- Passkey-Knopf auf der Seite "ADC Steuerung"; Befund: native Paperclip-Knoepfe umgehen das Gate (akzeptiert).
- Entscheidungssimulator (Monte Carlo, Spieltheorie), QRS-QAOA-Routing-Prototyp, Erklaerseiten DE/EN/TR, Second-Brain-Index mit Modell/Dimension, ruff-Bereinigung.

## Iteration 6 (gemergt, PR #6)
- Rollenmodell (ADR-0029): Agentenrollen im Broker erzwungen, Menschenrollen viewer/operator/admin im Plugin (`humanroles.ts`).

## Iteration 5 (Branch `iteration-4`, offen)
- Second Brain: Obsidian-Vault in Git (`second-brain/`), Vault-Check (`tests/brain/check_vault.py`, in CI), Indexer `adc-core brain-index` (SQLite, `bge-m3`, klassengefiltert, `secure_delete`), `brain-search`, `brain-forget`, `brain-status`.
- Broker-Tools `brain.search`/`brain.read` mit Klassengrenze und Audit nur mit Hashes; Container-Test ohne Netz.
- Agentenpfad nutzt das Second Brain ueber den Broker (Quellenangabe, Kontextklasse hebt die Datenklasse an).
- Plugin-Seite "ADC Second Brain" (lesend), Passkey-Freigabe per Handy (ADR-0027), Agentenansicht, Gebrauchsanweisung, Startskripte, H6-Anleitung.
- `adc-core verify --anchor-pubkey(-file)`: Anker mit eigenem Schluessel pruefbar.

## Iteration 4 (Branch `iteration-4`, offen)
- HITL-Inbox und Steuerung als Paperclip-Plugin-Seiten (signierte Freigaben, Pause/Fortsetzen/Kill-Switch, Audit `hitl_*`/`control_action`), E2E 24/24.
- Klassifizierung erzwungen im Agentenpfad (`blocked_secret`, fail-closed), Boersen-Regel `listed-market-event`.
- Credential-Broker-Prototyp (`adc-core broker`), Container-Test mit rootless Podman.
- Produktiv-Haertung: Sign-up zu, Skill-Policy getestet, `adc_anchor.sh`, ADR-0026 (Entwurf).
- Klassifizierung Holdout 12: Sicherheits-Gate nicht bestanden (AK-O offen).

## Iteration 3
Siehe `docs/iteration-3/ABNAHMEPROTOKOLL.md` (Sensitivitaets-Stimme, Audit-Plugin lesend, Egress erzwungen, Podman).

## Iteration 2 / 1 / 0
Siehe `docs/iteration-2/ABNAHMEPROTOKOLL.md` und die Iterationsordner unter `docs/`.
