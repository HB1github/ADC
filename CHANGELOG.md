# Changelog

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
