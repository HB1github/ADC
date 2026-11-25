import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

/**
 * Der Host laedt fuer alle Slots genau eine Datei (`dist/ui/index.js`) und importiert sie als
 * Blob-URL (ui/src/plugins/slots.tsx). Dort werden nur bare Specifier auf Shim-URLs umgeschrieben;
 * relative Importe wie "./board.js" kann der Browser in einem Blob nicht aufloesen. Eine Seite, die
 * nur in einer eigenen Datei steht, existiert fuer den Host nicht - der Slot bleibt leer, obwohl
 * Manifest und Route stimmen. Dieser Test haelt Manifest, Exporte und Bundle zusammen.
 *
 * Auf einem Host ohne Build (kein `dist/`) werden die Pruefungen uebersprungen; gebaut wird in der VM.
 */
const here = dirname(fileURLToPath(import.meta.url));
const dist = join(here, "..", "dist", "ui");
const manifestPath = join(here, "..", "dist", "manifest.js");
const built = existsSync(join(dist, "index.js")) && existsSync(manifestPath);
const skip = built ? false : "dist/ fehlt - erst bauen (npm run build)";
const indexJs = built ? readFileSync(join(dist, "index.js"), "utf8") : "";
const manifest = built ? (await import(manifestPath)).default : { ui: { slots: [] } };
const slots = manifest?.ui?.slots ?? [];

test("jeder Slot-Export steht im UI-Einstiegspunkt", { skip }, () => {
  assert.ok(slots.length > 0, "Manifest ohne Slots");
  const missing = slots
    .map((s) => s.exportName)
    .filter((name) => !new RegExp(`\\b${name}\\b`).test(indexJs));
  assert.deepEqual(missing, [], "Exporte fehlen im UI-Einstiegspunkt");
});

test("Assistent und Board sind Seiten mit eigener Route", { skip }, () => {
  const pages = slots.filter((s) => s.type === "page").map((s) => s.routePath);
  for (const route of ["adc-chat", "adc-board"]) assert.ok(pages.includes(route), `Route ${route} fehlt`);
});

test("UI-Einstiegspunkt ist gebuendelt und hat keine relativen Importe", { skip }, () => {
  const relative = indexJs.match(/from\s+["']\.\.?\//g) ?? [];
  assert.deepEqual(relative, [], "relative Importe im UI-Bundle");
  assert.ok(/"@paperclipai\/plugin-sdk\/ui"/.test(indexJs), "SDK-Import muss external bleiben");
});

test("Chat-Seite ist ohne Sprachaufnahme gebaut (P0.5)", { skip }, () => {
  assert.ok(!/getUserMedia|MediaRecorder/.test(indexJs), "Chat-Seite darf in P0.5 kein Mikrofon oeffnen");
});
