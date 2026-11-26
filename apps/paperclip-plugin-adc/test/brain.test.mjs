import { test } from "node:test";
import assert from "node:assert/strict";
import { brainActivity } from "../src/brain.ts";

const now = 10 * 86_400_000;
const call = (ts, tool, decision, reason) => ({ ts, event_type: "broker_call", payload: { tool, decision, reason, run_id: "r" } });

test("zaehlt nur Second-Brain-Zugriffe der letzten 24 Stunden", () => {
  const calls = [ // neueste zuerst, wie `audit-export` liefert
    call(now - 1, "brain.search", "allow"),
    call(now - 2, "brain.read", "deny", "class_too_high"),
    call(now - 3, "web.get", "deny", "path_not_allowed"),
    call(now - 2 * 86_400_000, "brain.search", "allow"),
  ];
  const forgets = [{ ts: now - 5, event_type: "brain_forget", payload: {} }, { ts: 1, event_type: "brain_forget", payload: {} }];
  const a = brainActivity(calls, forgets, now);
  assert.equal(a.searches_24h, 1);
  assert.equal(a.reads_24h, 1);
  assert.deepEqual(a.denied_24h, { class_too_high: 1 });
  assert.equal(a.forgets_24h, 1);
  assert.deepEqual(a.recent.map((r) => r.tool), ["brain.search", "brain.read", "brain.search"]);
});
