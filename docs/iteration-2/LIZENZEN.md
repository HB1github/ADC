# Lizenzbewertung Paperclip-Abhaengigkeiten (WP7, AK-F)

Stand 2026-11-21. Gegenstand: VM-Installation `~/paperclip` (Pin v2026.1117.0, Commit c0f1328, laut `infrastructure/vm/paperclip.pin`). Vorarbeit: `docs/iteration-1/SPIKE_ERGEBNISSE.md` (Spike 7).
Methode [FAKT]: `package.json`, `LICENSE*`/`README` im Paketverzeichnis unter `~/paperclip/node_modules/.pnpm/`, Abhaengigkeitspfade aus `pnpm-lock.yaml` und den `package.json` des Baums. Kein Netzzugriff, keine Registry-Abfrage. Keine Rechtsberatung; juristische Aussagen sind [ANNAHME] und fuer Hakan/Jurist markiert.

## 1. Pakete ohne erkennbare Lizenz (Spike 7: 10 + 1)

Alle sind Laufzeit-Pfad (`dependencies`/`optionalDependencies`), nicht Dev/Build, ausser wo vermerkt.

| # | Paket / Version | Pfad | Tatsaechliche Lizenz | Nutzung | Risiko | Empfehlung |
|---|---|---|---|---|---|---|
| 1 | `@anthropic-ai/claude-agent-sdk` 0.3.286 (zusaetzlich 0.3.328 im `.pnpm`-Store) | transitiv: `server` und `adapter-claude-local` -> `@agentclientprotocol/claude-agent-acp` 0.73.0 (Override auf 0.3.286 in Root-`package.json`) | `package.json`: "SEE LICENSE IN README.md"; `LICENSE.md`: "(c) Anthropic PBC. All rights reserved. Use is subject to the Legal Agreements ..." [FAKT]. Proprietaer | Unveraendert installiert, nur genutzt wenn Adapter `claude_local` aktiv | mittel (proprietaer, Nutzung nur nach Anthropic-Bedingungen, keine Weitergabe) | Adapter nicht aktivieren; Paket nicht weitergeben |
| 2 | `@anthropic-ai/claude-agent-sdk-linux-x64` und `-linux-x64-musl` 0.3.286 / 0.3.328 | Plattform-Binaerpakete (`claude`) des SDK, optionalDependencies von #1 | `LICENSE.md` wie #1; Feld "SEE LICENSE IN LICENSE.md" [FAKT]. Proprietaeres Binary | Native CLI, nur bei aktivem Adapter ausgefuehrt | mittel | wie #1 |
| 3 | `@cursor/sdk` 1.0.28 | direkt: `packages/adapters/cursor-cloud` (`dependencies`); ueber `server` -> `adapter-cursor-cloud` | `LICENSE.md`: "(c) Anysphere Inc. All rights reserved. Use is subject to Cursor's Terms of Service" [FAKT]. Proprietaer | Unveraendert; Cursor-Cloud-Adapter | mittel bis hoch (Cursor-Cloud-Dienst = Egress; AGB-Bindung) | Adapter `cursor_cloud` nicht aktivieren; nicht weitergeben |
| 4 | `@cursor/sdk-linux-x64` 1.0.28 | optionalDependency von #3 | `package.json`: "SEE LICENSE IN LICENSE.md"; im Paketverzeichnis liegt keine LICENSE-Datei (nur bin, vendor, README.md) [FAKT]. Vermutlich wie #3 [ANNAHME] | wie #3 | mittel | wie #3 |
| 5 | `@github/copilot-linux-x64` 1.0.88 | `optionalDependencies` von `server` und `packages/paperclip-runner` (direkt) | `LICENSE.md` "GitHub Copilot CLI License": nicht-exklusive Lizenz zum Installieren/Ausfuehren; Weitergabe nur unveraendert, nur als Teil einer Anwendung mit wesentlicher Eigenfunktion, Lizenztext beilegen, kein Modifizieren/Ableiten; Nutzung kann GitHub-Dienste/Terms erfordern [FAKT]. Proprietaer, aber Redistribution bedingt erlaubt | Unveraendertes Binary, nur bei Copilot-Adapter genutzt | mittel (Nutzung intern unkritisch, Weitergabe bedingt) | Nicht aktivieren; bei interner Nutzung keine Pflichten ausser Einhaltung; bei Weitergabe Bedingungen aus Abschnitt 2 des Textes pruefen |
| 6 | `opencode-linux-x64`, `-x64-baseline`, `-x64-musl`, `-x64-baseline-musl` 1.18.34 | transitiv: `server` und `packages/paperclip-runner` -> `opencode-ai` 1.18.34 (optionalDependencies) | `package.json` ohne Lizenzfeld, keine LICENSE-Datei im Paket (nur `bin/opencode`) [FAKT]. Uebergeordnetes `opencode-ai` 1.18.34: `"license": "MIT"` mit `LICENSE`-Datei [FAKT]. Dass die Binaerpakete unter derselben MIT stehen, ist [ANNAHME] | Unveraendertes Binary, nur bei Adapter `opencode_local` | niedrig bis mittel (Elternpaket MIT, Binaerpakete formal ohne Angabe) | Nicht aktivieren; Lizenz der Plattformpakete bei Upstream bestaetigen [OFFEN] |
| 7 | `khroma` 2.1.0 | transitiv: `ui` -> `mermaid` 12.1.0 (`ui` `dependencies`; im UI-Bundle gebuendelt) | `license`-Datei im Paket: MIT, Copyright Fabio Spampinato, Andrew Maney [FAKT]; `package.json` hat kein `license`-Feld (daher "Unknown"/"SEE LICENSE") | Im statischen UI-Bundle enthalten | niedrig (kein Lizenzproblem, nur Metadatenluecke) | Unkritisch; MIT-Hinweis bei Weitergabe des UI-Bundles beilegen |

Anmerkung [FAKT]: Spike 7 zaehlte `@anthropic-ai/claude-agent-sdk*`, `@cursor/sdk*`, `@github/copilot-linux-x64`, `opencode-linux-x64*`, `khroma` als Sammelgruppen (je mehrere Plattform-/Versionsvarianten).

## 2. Copyleft-/Schwach-Copyleft-Pakete

| Paket / Version | Pfad | Lizenz [FAKT] | Nutzung | Risiko | Empfehlung |
|---|---|---|---|---|---|
| `lightningcss` 1.32.0 und 1.33.0 sowie `lightningcss-linux-x64-gnu/-musl` (je 1.32.0, 1.33.0) | transitiv: `vite` (peer/optional, 1.33.0 fuer vite 6.4.3/8.2.2) und `@tailwindcss/node` 4.3.3 (1.32.0); `vite`/`@tailwindcss/vite` stehen in `devDependencies` von `ui` und `server` | `MPL-2.0` (package.json + volle `LICENSE`) [FAKT] | Unveraendertes natives Node-Addon (`.node`) im Build-Pfad (CSS-Verarbeitung); nicht Teil der Laufzeit des Servers [ANNAHME: Build/Dev-Pfad, nicht im ausgelieferten UI-Bundle] | niedrig | Unveraendert nutzen; keine Pflichten bei interner Nutzung |
| `@img/sharp-libvips-linux-x64` und `-linuxmusl-x64` 1.3.3 | transitiv: `server` -> `sharp` 0.35.4 (`dependencies`, optionalDependencies des sharp-Pakets); genutzt u. a. in `server/src/routes/org-chart-svg.ts`, `services/agent-avatar-worker.ts` | `LGPL-3.0-or-later` (package.json); README listet Teilbibliotheken (libvips, glib, pango, librsvg, libheif, libexif ... LGPLv3) [FAKT] | Vorkompilierte Shared Library `lib/libvips-cpp.so.8.18.6`, zur Laufzeit dynamisch von `sharp` geladen, unveraendert [FAKT] | mittel bei Weitergabe, niedrig bei rein interner Nutzung | siehe Abschnitt 3 |
| `elkjs` 0.9.3 | transitiv: `ui` -> `mermaid` 12.1.0 | `EPL-2.0` (schwaches Copyleft, datei-/modulbezogen) [FAKT] | Unveraendert im UI-Bundle | niedrig | Bei Weitergabe des UI-Bundles Lizenztext und Quellhinweis beilegen |
| `(MIT OR GPL)` 1 Paket, Python-2.0 1 Paket | Paketnamen nicht erneut ermittelt | aus Spike 7 uebernommen | - | niedrig (MIT waehlbar; Python-2.0 permissiv) | [OFFEN]: Namen ermitteln und eintragen |

## 3. MPL-2.0 und LGPL-3.0: Pflichten bei unveraendertem Einsatz [ANNAHME] (fuer Hakan/Jurist)

Keine Rechtsberatung; allgemeine Lesart der Lizenztexte.

- Rein interne Nutzung in der VM (kein Weitergeben an Dritte): MPL-2.0 und LGPL-3.0 knuepfen Pflichten im Kern an Verbreitung/"Conveying". Bei ausschliesslich interner Ausfuehrung entstehen in der Regel keine Veroeffentlichungs- oder Quellcodepflichten. [ANNAHME] Ob Weitergabe an Konzernunternehmen, Kunden oder Auftragnehmer als Verbreitung gilt, ist [OFFEN] (Jurist).
- MPL-2.0 (lightningcss): Dateibezogenes Copyleft. Unveraenderte Nutzung/Weitergabe: Lizenztext beilegen und Quellcode der MPL-Dateien verfuegbar machen (Hinweis auf Upstream-Repo genuegt in der Praxis meist). Aenderungen an MPL-Dateien muessen unter MPL offengelegt werden; eigener Code in anderen Dateien bleibt davon frei. ADC aendert lightningcss nicht [FAKT: nur Nutzung geplant].
- LGPL-3.0 (libvips-Binaerpaket): Bei unveraenderter dynamischer Verlinkung (`sharp` laedt `.so` zur Laufzeit) bleibt der eigene Code unter eigener Lizenz. Bei Weitergabe: LGPL-Text und Hinweise beilegen, Quellcode-Angebot/-Zugang fuer die LGPL-Bibliothek, Austausch der Bibliothek durch den Nutzer muss moeglich bleiben (bei dynamischem Laden der Fall; `.so` ist ersetzbar), Reverse-Engineering zum Debuggen solcher Aenderungen nicht untersagen. [ANNAHME]
- Prozess-Adapter-Modell (ADC spricht Paperclip nur ueber `process`-Adapter/HTTP, kein Linken von ADC-Code gegen diese Bibliotheken): Trennung per Prozessgrenze fuehrt nach gaengiger Lesart nicht zu einem "Combined/Derivative Work" des ADC-Codes. Rust-Seite von ADC bleibt unberuehrt (`cargo deny check licenses` ok, siehe Spike 7). [ANNAHME], juristisch zu bestaetigen.
- Wo das Modell kippt [ANNAHME]: Weitergabe eines VM-Images oder Containers mit `node_modules` an Dritte (loest Weitergabepflichten fuer ALLE enthaltenen Pakete aus, inkl. proprietaerer Binaries aus Abschnitt 1).

## 4. Fazit

- [FAKT] Von den "Unknown"-Paketen sind 6 Gruppen proprietaer bzw. unklar (Anthropic SDK + Binaries, Cursor SDK + Binary, Copilot CLI, opencode-Binaerpakete); `khroma` ist tatsaechlich MIT. Alle gehoeren zu optionalen Agent-Adaptern, nicht zum `process`-Adapter.
- [FAKT] MPL-2.0 (lightningcss) liegt im Build-/Dev-Pfad; LGPL (libvips) wird zur Laufzeit dynamisch geladen; EPL-2.0 (elkjs) ist im UI-Bundle.
- [EMPFEHLUNG] Interne Nutzung in der VM: vertretbar. Nur `process`-Adapter aktivieren; Adapter claude_local, cursor_cloud, copilot, opencode_local aus. VM-Image/`node_modules` nicht weitergeben, bis Jurist geprueft hat. Bei spaeterer Weitergabe: SBOM mit Lizenztexten (z. B. `pnpm licenses list --prod --json`) beilegen und proprietaere Pakete entfernen (`pnpm install --prod` mit Filter bzw. Entfernen der Adapter).
- [EMPFEHLUNG] Gesamtrisiko: niedrig (intern, nur `process`-Adapter); mittel bei Weitergabe.

## 5. [OFFEN]

1. [OFFEN] Herkunft von `@anthropic-ai/claude-agent-sdk` 0.3.328 im `.pnpm`-Store: `pnpm-lock.yaml` nennt nur 0.3.286 (Override); nicht weiter aufgeloest.
2. [OFFEN] Lizenz der `opencode-linux-x64*`-Plattformpakete und von `@cursor/sdk-linux-x64` (keine LICENSE-Datei im Paket); Upstream-Bestaetigung ausstehend (kein Netzzugriff genutzt).
3. [OFFEN] Namen der Pakete `(MIT OR GPL)` und `Python-2.0`.
4. [OFFEN] Juristische Bewertung: Weitergabe-Begriff (intern/Konzern/Kunde), MPL-/LGPL-/EPL-Pflichten, Nutzungsbedingungen von Anthropic/Cursor/GitHub fuer einen spaeteren Einsatz der Adapter (Hakan/Jurist).
5. [OFFEN] Ob lightningcss tatsaechlich nicht im ausgelieferten Laufzeit-Pfad liegt (nur Pfad ueber `devDependencies` geprueft, kein Laufzeitnachweis).
6. [OFFEN] Befund gilt nur fuer Commit c0f1328; Aktualisierung des Pins erfordert Wiederholung.
