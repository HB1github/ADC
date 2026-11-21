# ADC Audit & Sicherheit (Paperclip-Plugin, nur lesend)

Zeigt im Paperclip-UI die signierte ADC-Audit-Kette: `verify`-/Anker-Status, Laeufe (Agent, Status, Datenklasse, Tier, Modell, Klassifizierungsgrund), Klassifizierungs-Statistik, letzte Eintraege. Seite `/<company-prefix>/adc` und Dashboard-Widget. Schreibt nichts; ruft nur `adc-core audit-export` (Lesezugriff) auf.

Installation (Dev, VM; Plugin in `packages/plugins/examples/adc-audit-view` kopieren, bauen):
1. `npx tsc` im Plugin-Ordner (dist/ entsteht), Paperclip starten.
2. `POST /api/plugins/install {"packageName": "<pfad>", "isLocalPath": true}` (Instanz-Admin) oder `npx paperclipai plugin install <pfad>`.
3. Konfiguration (`POST /api/plugins/<id>/config`, `configJson`): `auditDb`, `pubkeyFile`, optional `anchorsFile`, `coreBin`. Umgebungsvariablen des Servers erreichen den Worker nicht (Isolation).
Zugriff nur ueber Loopback; aus dem Host per `ssh -L 3100:127.0.0.1:3100`.
