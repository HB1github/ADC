# Agentenansicht im ADC-Plugin (Konzept, nach AK-O; Wunsch Hakan 2026-11-21)

Ziel: Agenten wie bei Trinity sehen und steuern - Status, Aktivitaet, Buttons aktivieren/deaktivieren. Umsetzung als neue Plugin-Seite `/ADC/adc-agents` (Karten und Tabelle), Capabilities `agents.read/pause/resume` sind vorhanden.

## Aus Trinity uebernehmen (Quelle: `src/frontend/src/views/Dashboard.vue`, `components/FleetGrid.vue`)
- Drei Ansichten umschaltbar: Karten/Grid (Standard), Liste/Tabelle, spaeter Timeline.
- Je Agent eine Karte: Name/Rolle, Status-Ampel (aktiv/idle/pausiert/Fehler; Trinity: `activityState`), letzter Lauf, Anzahl Laeufe heute, Fehler, Datenklasse/Tier des letzten Laufs (ADC-eigen).
- Buttons je Karte: Aktivieren (Fortsetzen) / Deaktivieren (Pausieren) wie Trinity-Autonomie-Toggle; Bestaetigungsdialog, Pflicht-Begruendung, signierter Audit-Eintrag `control_action` (bestehender Pfad aus `/ADC/adc-control`). Fortsetzen nur mit Token (risikoerhoehend), Pausieren ohne.
- Filter/Tags (Abteilung, Status), Kopfzeile mit Summen (aktiv/pausiert/Fehler), Kill-Switch global.
- Klick auf Karte: Run-Detail (Zeitleiste aus Audit: run_start, classify_decision, model_call, run_end).

## Nicht uebernehmen
Drag-and-drop-Layout, Abteilungszonen, Berichtslinien (Zusatzumfang), Terminal-Zugriff.

## Abnahme (Entwurf)
Karten zeigen alle Agenten der Instanz mit Status; Aktivieren/Deaktivieren wirkt nachweislich (E2E wie `test_inbox_e2e.py`), Audit-Eintrag verifiziert, Rollen nur Board-User, Screenshot-Beleg.
