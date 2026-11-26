# Fortschritt Iteration 8 (autonom, 2026-11-23)

Format: Stand je Arbeitspaket (WP) laut `ITERATION_8_PROMPT.md`.

| WP | Stand | Beleg |
|---|---|---|
| WP1 ADR Modellwahl je Rolle | Entwurf `DECISIONS/ADR-0031-modellwahl-je-rolle.md` (`proposed`), Dauerlast der Top-3 (5 min) eingetragen: 0 Fehler, 100 % GPU, stabil | `~/Projekte/adc-model-bench/dauerlast/` |
| WP2 Rollen/Budget durchsetzen | **Rollen im Betrieb umgesetzt** (`BETRIEB_BROKER.md`); Budget zurueckgestellt (Befund unten) | `services/adc-core/src/router/mod.rs` (`EXTERNAL_TIERS_ACTIVE = false`), `docs/iteration-6/ABNAHMEPROTOKOLL.md` |
| WP3 Klassifizierung (optional) | nicht begonnen, wartet auf Hakans Wunsch | - |
| WP4 Paperclip-Luecke | dokumentiert als akzeptiert (`docs/iteration-7/TESTINSTANZ_ZWEITES_KONTO.md`) | - |
| WP5 CI/Hygiene | CHANGELOG/README aktualisiert (`286f630`); Lizenz-Rest geprueft; offen: gitleaks-Fingerprint, HITL-Terminal-Token-Test (beides Hakan) | siehe unten |
| WP6 Abnahme | folgt | - |

## Befund WP2 (ehrlich)
- Das `budget_limit` in den Rollen-YAMLs ist ein Platzhalter (EUR je Monat, `ANNAHME`). Es gibt **keine Kostenerfassung** im Router; externe Tiers (T1/T2) sind im MVP **abgeschaltet** (`EXTERNAL_TIERS_ACTIVE = false`, jeder Aufruf ausser T0 wird abgelehnt). Lokale Modelle (T0) kosten 0. Eine Budgetpruefung haette heute nichts zu begrenzen und wuerde nur totem Code entsprechen.
- `roles_file` ist im Betrieb nicht gesetzt, weil **kein Broker im Paperclip-Betrieb** laeuft (der Broker ist ein Prototyp mit Container-Test). Die Rollen werden im Plugin (`humanroles.ts`) und im Broker-Test erzwungen, nicht im laufenden Agentenpfad.
- [EMPFEHLUNG] Zuerst "Broker in den Paperclip-Betrieb nehmen" (eigener Arbeitsblock, Architekturentscheidung Hakan), dann Budgeterfassung mit Aktivierung externer Tiers (Cloud nur fuer Public/synthetisch, Kosten nur auf Hakans Wort). Bis dahin bleibt das Budget als dokumentierte Luecke.

## Lizenz-Rest (ADR-0001 §7.7)
Gepruefte Dateien in `~/paperclip` (VM): `LICENSE`, `packages/adapters/hermes/LICENSE`, `packages/shared/src/cliplab/LICENSE`, `ui/public/brands/adapters/LICENSE`, `skills/complain/LICENSE`, `skills/suggestion-box/LICENSE`, `packages/teams-catalog/.../speko-company-phone-agent/LICENSE`: **alle MIT**. Transitive npm-Abhaengigkeiten aufgenommen (2026-11-24, 1413 Pakete): siehe `docs/iteration-8/NPM_LIZENZEN.md` – keine GPL/AGPL im Pflichtbaum, 9 Pakete mit proprietaerer Adapter-Lizenz (Claude-/Cursor-SDK, Copilot-CLI) duerfen nicht mitgeliefert werden, MPL/LGPL/EPL nur unveraendert genutzt. `deny.toml` deckt weiterhin nur Rust ab.
