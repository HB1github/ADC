# Abnahmeprotokoll Iteration 8 (Stand 2026-11-23, autonom erstellt)

Ampel: erfuellt / teilweise / nicht erfuellt / zurueckgestellt. Befunde ehrlich, keine Schwellen veraendert.

| AK | Kriterium | Stand | Beleg |
|---|---|---|---|
| AK-P | ADR "Modellwahl je Rolle" mit Messbelegen, Dauerlast dokumentiert | **erfuellt** (mit Rest) | `DECISIONS/ADR-0031-modellwahl-je-rolle.md` (`accepted`, Option B); Dauerlast: `gemma4:e4b` 60 min (300 Anfragen, 0 Fehler, stabil), `qwen3.5:4b`/`gemma4:12b` nur 5 min; `second_brain_knowledge` ohne Modell |
| AK-Q | Rollen-/Budgetgrenzen in Tests nachgewiesen | **teilweise** | Rollen im Betrieb nachgewiesen (`BETRIEB_BROKER.md`: unbekannt/inaktiv/ohne Rolle/ohne Tool/zu hohe Klasse abgelehnt, echte Paperclip-Laeufe `research`/`qm` ueber den Broker, Kette `OK: 155`); Budget zurueckgestellt (externe Tiers aus, keine Kostenerfassung) |
| AK-R | CI gruen auf `main`; offene Punkte aus Iteration 7 abgearbeitet oder entschieden | **erfuellt** (mit Rest) | CI `main`: `ci` und `secret-scan` success; Passkey/Aufraeumen/H6 erledigt; Rest: gitleaks-Fingerprint, HITL-Terminal-Token-Test (Hakan), npm-Lizenzen transitiv |
| AK-O | nur falls WP3 | **nicht gewaehlt** | AK-O bleibt als Verfehlung akzeptiert |

## Umgesetzt
WP1 (ADR-Entwurf + Dauerlast), WP5 (CHANGELOG/README, Lizenz-Rest der Paperclip-Pakete: alle MIT), WP4 (Luecke dokumentiert).

## Offen fuer Hakan
1. ADR-0031 `accepted`? (Option B empfohlen: `gemma4:e4b`, `qwen3.5:4b`, `gemma4:12b`.)
2. Budget je Rolle: erst sinnvoll, wenn externe Tiers aktiviert werden (Cloud nur Public/synthetisch, Kosten nur auf Hakans Wort).
3. Optional: 60-Minuten-Dauerlast; neuer Ansatz AK-O mit Holdout 14 (WP3); gitleaks-Fingerprint; Terminal-Token-Test.
4. Merge des Branches `iteration-8-plan` (PR).
