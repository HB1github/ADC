import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// Prueft den Quelltext: jede Seite braucht zu jeder Anfrage einen Handler im Plugin-Worker,
// sonst zeigt der Host nur "No data handler registered".
const src = join(dirname(fileURLToPath(import.meta.url)), "..", "src");
const ui = readdirSync(join(src, "ui")).map((f) => readFileSync(join(src, "ui", f), "utf8")).join("\n");
const worker = readFileSync(join(src, "worker.ts"), "utf8");
const keys = (text, re) => [...new Set([...text.matchAll(re)].map((m) => m[1]))].sort();

for (const [kind, hook, register] of [["Daten", "usePluginData", "ctx\\.data\\.register"], ["Aktion", "usePluginAction", "ctx\\.actions\\.register"]]) {
  test(`${kind}: jede Anfrage der Oberflaeche hat einen Handler`, () => {
    const wanted = keys(ui, new RegExp(`${hook}(?:<[^>]*>)?\\("([a-z-]+)"`, "g"));
    const offered = keys(worker, new RegExp(`${register}\\("([a-z-]+)"`, "g"));
    assert.ok(wanted.length > 0);
    assert.deepEqual(wanted.filter((k) => !offered.includes(k)), []);
  });
}

test("Chat und Stimme koennen nichts freigeben oder steuern (ADR-0034)", () => {
  const chat = readFileSync(join(src, "ui", "chat.tsx"), "utf8");
  assert.deepEqual(keys(chat, /usePluginAction(?:<[^>]*>)?\("([a-z-]+)"/g), ["chat", "voice-say", "voice-transcribe"]);
  assert.doesNotMatch(chat, /DecisionCard|PasskeyButton/);
});
