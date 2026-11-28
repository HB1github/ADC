# ADC Audit & Sicherheit (Paperclip-Plugin)

Zeigt im Paperclip-UI die signierte ADC-Audit-Kette: `verify`-/Anker-Status, Laeufe (Agent, Status, Datenklasse, Tier, Modell, Klassifizierungsgrund), Klassifizierungs-Statistik, letzte Eintraege. Seite `/<company-prefix>/adc` und Dashboard-Widget. Die Ansichten lesen nur (`adc-core audit-export`). Freigaben prueft und schreibt allein `adc-core` (`approve`, `approve-passkey`); `Fortsetzen` legt zuerst eine Anfrage in die Kette und geschieht erst nach der Freigabe. Pausieren geschieht immer.

Tests ohne Build (Node 24, laeuft auch in `tools/ci-local.sh` und der CI; `approvals.test.mjs` braucht `ADC_CORE_BIN`): `node --import ./test/ts-resolve.mjs --test test/*.test.mjs`. Die Bundle-Pruefungen in `pages.test.mjs` brauchen `dist/` und werden sonst uebersprungen.

Installation (Dev, VM; Plugin in `packages/plugins/examples/adc-audit-view` kopieren, bauen):
1. `npm run build` im Plugin-Ordner. Das ist `tsc` **plus** `node scripts/build-ui.mjs`: der Host importiert
   `dist/ui/index.js` als Blob-URL und kann relative Importe (`./board.js`) dort nicht aufloesen, deshalb wird
   der UI-Einstiegspunkt mit esbuild gebuendelt. React und `@paperclipai/plugin-sdk/ui` bleiben external und
   kommen aus der Host-Bruecke; esbuild ist im Paperclip-Workspace bereits vorhanden.
2. `POST /api/plugins/install {"packageName": "<pfad>", "isLocalPath": true}` (Instanz-Admin) oder `npx paperclipai plugin install <pfad>`.
3. Konfiguration (`POST /api/plugins/<id>/config`, `configJson`). Die Config ist mandantenbezogen: der Worker
   liest sie mit `ctx.config.get(companyId)`. Pflicht: `auditDb`, `pubkeyFile`, `coreBin`. Fuer den Chat
   zusaetzlich `assistantScript`, `assistantRole`, `assistantMaxClass`, `sessionsDir`, `brainSocket`,
   `rolesFile`, `toolsFile`. Fuer Freigaben (ADR-0035): `auditKeyFile`, `approverPubkeyFile` (Token) und
   `approversFile` (Passkey: `{rp_id, origin, approvers: {<name>: {ed25519, passkeys: [{credential_id, spki}]}}}`;
   ohne Datei oder ohne eingetragenen Passkey lehnt `adc-core` ab). Ohne `assistantScript` ist die Chat-Seite gesperrt. Umgebungsvariablen des Servers erreichen den Worker nicht (Isolation).
Zugriff nur ueber Loopback; aus dem Host per `ssh -L 3100:127.0.0.1:3100`.
