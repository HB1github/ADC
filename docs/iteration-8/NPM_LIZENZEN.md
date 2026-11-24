# Lizenz-Rest: transitive npm-Abhängigkeiten (ADR-0001 §7.7)

Stand 2026-11-24, geprüft in der VM (`~/paperclip`, pnpm-Store). Beantwortet den letzten offenen Punkt aus dem Lizenz-Rest: „Lizenzen der transitiven npm-Abhängigkeiten (Unknown/MPL/LGPL laut Iteration 1)“. `deny.toml` deckt nur Rust ab, deshalb diese eigene Aufnahme.

## 1. Verfahren

Alle Pakete im pnpm-Store (`node_modules/.pnpm/<name>@<version>/node_modules/<name>/package.json`) wurden einmalig gelesen, je `name@version` dedupliziert und nach `license`-Feld gruppiert. Keine Lizenzdatei wurde verändert; `node_modules` ist nicht versioniert.

```bash
# in der VM, im paperclip-Ordner
node -e '…'   # Skript siehe Anhang „Reproduktion“
```

Ergebnis: **1413 eindeutige Pakete** (5074 Store-Einträge, weil pnpm mehrere Instanzen je Version hält).

## 2. Verteilung (dedupliziert)

| Lizenz | Pakete | Einordnung |
|---|---:|---|
| MIT | 1108 | permissiv |
| Apache-2.0 (inkl. `apache-2.0`) | 157 | permissiv, NOTICE/Attribution |
| ISC | 64 | permissiv |
| BSD-3-Clause / BSD-2-Clause / BSD | 38 | permissiv, Attribution |
| BlueOak-1.0.0 | 5 | permissiv |
| Unlicense / 0BSD / MIT-0 | 7 | permissiv, keine Attribution |
| MPL-2.0 (inkl. `MPL OR Apache`, dompurify) | 9 | schwaches Copyleft, dateibezogen |
| LGPL-3.0-or-later | 2 | schwaches Copyleft (`@img/sharp-libvips-*`) |
| EPL-2.0 | 1 | schwaches Copyleft (`elkjs`) |
| AFL-2.1 OR BSD-3-Clause | 1 | wählbar → BSD-3 (`json-schema`) |
| MIT OR GPL-3.0-or-later | 1 | wählbar → MIT (`jszip`) |
| MIT AND Zlib | 1 | permissiv |
| Python-2.0 | 1 | permissiv (`argparse`) |
| CC-BY-4.0 / CC0-1.0 | 2 | Daten/Assets (`caniuse-lite`) |
| „SEE LICENSE IN …“ | 9 | **proprietär**, siehe §4 |
| MISSING | 5 | nach Prüfung MIT, siehe §3 |

**Keine GPL-/AGPL-/SSPL-/BUSL-Pflichtabhängigkeit.** Die einzigen GPL-Optionen (`jszip`, `json-schema`) sind Doppellizenzen, bei denen die permissive Variante gewählt wird.

## 3. Die „MISSING“-Einträge

`license` fehlt nur im `package.json`-Metadatensatz, nicht in der Lizenz:

- `khroma@2.1.0` – eigene `license`-Datei, MIT (Fabio Spampinato/Andrew Maney).
- `opencode-linux-x64@1.18.34` (+ `-baseline`, `-musl`-Varianten) – Plattform-Binärpakete von `opencode-ai@1.18.34`, dessen `LICENSE` MIT ist („Copyright (c) 2025 opencode“).

Damit ist der Iteration-1-Befund „Unknown“ aufgelöst.

## 4. Proprietäre Adapter-SDKs (nicht redistributierbar)

Diese Pakete tragen kein SPDX-Feld, sondern eine eigene Lizenzdatei. Sie gehören zu optionalen Agenten-Adaptern, nicht zum ADC-Kern:

| Paket | Zweck | Lizenz |
|---|---|---|
| `@anthropic-ai/claude-agent-sdk*` | Claude-Agent-Adapter (`@agentclientprotocol/claude-agent-acp`) | Anthropic-Commercial-Terms („SEE LICENSE IN README.md“) |
| `@cursor/sdk*` (cursor-cloud-Adapter) | Cursor Cloud | „Cursor SDK License, © Anysphere Inc., All rights reserved, subject to Cursor ToS“ |
| `@github/copilot-linux-x64` | Copilot-CLI-Transport | GitHub Copilot CLI License: Nutzung erlaubt, **unveränderte** Weitergabe als Teil einer Anwendung erlaubt, keine Ableitungen |

Konsequenz: Wer Paperclip/ADC weitergibt, muss diese Adapter-Pakete aus dem Lieferumfang nehmen oder die jeweiligen Bedingungen erfüllen. Für den reinen ADC-Betrieb (Worker, Bridge, Broker, Plugin) werden sie nicht gebraucht.

## 5. Pflichten bei einer Weitergabe

1. **Attribution** für MIT/BSD/ISC/Apache: Lizenztexte und Copyright-Hinweise mitliefern. Bei Apache-2.0 zusätzlich `NOTICE`, falls vorhanden.
2. **MPL-2.0** (`axe-core`, `lightningcss`, `dompurify` wahlweise Apache): Copyleft gilt nur je Datei. Unveränderte Nutzung erfüllt das; Änderungen an MPL-Dateien müssen offengelegt werden.
3. **LGPL-3.0** (`@img/sharp-libvips-*`): dynamisch geladene Bibliothek, unverändert. Zulässig, solange der Empfänger sie durch eine eigene Version ersetzen kann – bei gebündelten Binärpaketen praktisch nur durch erneutes Verlinken/Ersetzen möglich; im Zweifel Paket nicht mitliefern (Bildverarbeitung ist kein ADC-Kernpfad).
4. **EPL-2.0** (`elkjs`, Graph-Layout im UI): unverändert genutzt, Quelloffenlegung nur bei Änderungen.
5. **CC-BY-4.0** (`caniuse-lite`): Attribution in den Lizenzhinweisen.

## 6. Ergebnis

- Der offene Punkt „transitive npm-Lizenzen“ ist **abgearbeitet**: vollständige Aufnahme, keine unbekannte Pflichtlizenz, keine GPL/AGPL im Pflichtbaum.
- Verbleibende Pflicht ist keine Unbekannte mehr, sondern eine dokumentierte **Attributions-/Redistributionsaufgabe**, falls ADC je außerhalb dieses Rechners verteilt wird (Interim: interne Nutzung, keine Weitergabe).
- Einzige echte Einschränkung: die proprietären Adapter-SDKs (§4) dürfen nicht mitgeliefert werden.

Hinweis: Die Aufnahme ist eine Metadaten-Auswertung, keine Rechtsberatung. Bei einer echten Veröffentlichung sollte jemand mit Lizenzrecht die §§4–5 gegenlesen.

## Anhang: Reproduktion

```bash
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 'cd ~/paperclip && node -e "
const fs=require(\"fs\"),path=require(\"path\");const base=\"node_modules/.pnpm\";
const seen=new Map();
for (const d of fs.readdirSync(base)) { const nm=path.join(base,d,\"node_modules\"); if(!fs.existsSync(nm)) continue;
  for (const p of fs.readdirSync(nm)) { if(p.startsWith(\".\")) continue;
    const subs=p.startsWith(\"@\")?fs.readdirSync(path.join(nm,p)).map(s=>path.join(p,s)):[p];
    for (const s of subs) { const pj=path.join(nm,s,\"package.json\"); if(!fs.existsSync(pj)) continue;
      try { const j=JSON.parse(fs.readFileSync(pj,\"utf8\")); const k=j.name+\"@\"+j.version; if(seen.has(k))continue;
        let l=j.license; if(!l&&j.licenses) l=Array.isArray(j.licenses)?j.licenses.map(x=>x.type).join(\" OR \"):j.licenses.type;
        seen.set(k,l||\"MISSING\"); } catch(e){} } } }
const by={}; for(const v of seen.values()) by[v]=(by[v]||0)+1;
console.log(\"eindeutig:\",seen.size);
for(const [k,v] of Object.entries(by).sort((a,b)=>b[1]-a[1])) console.log(v,k);
"'
```
