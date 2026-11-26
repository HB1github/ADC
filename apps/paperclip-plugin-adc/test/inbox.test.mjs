import { test } from "node:test";
import assert from "node:assert/strict";
// Direkt aus der Quelle (Node 24 entfernt die Typen selbst), kein Build noetig.
import { buildInbox, exportArgs, inboxExportArgs } from "../src/inbox.ts";

let seq = 0;
const ev = (event_type, payload) => ({ seq: ++seq, ts: seq, event_type, actor: "a", payload });
const request = (hash) => ev("hitl_request", { issue_id: "X-1", diff_hash: hash, author: "agent:qm", risk: "medium" });
const open = (inbox) => inbox.pending.map((x) => x.diff_hash);

for (const type of ["hitl_approved", "hitl_denied"]) {
  test(`${type} schliesst nur die Anfrage mit demselben Diff-Hash`, () => {
    const inbox = buildInbox([request("sha256:a"), request("sha256:b"), ev(type, { issue_id: "X-1", diff_hash: "sha256:b" })]);
    assert.deepEqual(open(inbox), ["sha256:a"]);
    assert.equal(inbox.decided[0].diff_hash, "sha256:b");
  });
}

test("Entscheidung ueber einen unbekannten Hash schliesst nichts", () => {
  const inbox = buildInbox([request("sha256:a"), ev("hitl_approved", { issue_id: "X-1", diff_hash: "sha256:z" })]);
  assert.deepEqual(open(inbox), ["sha256:a"]);
});

test("Altbestand ohne Diff-Hash wird weiter ueber die ID zugeordnet", () => {
  const inbox = buildInbox([request("sha256:a"), ev("hitl_denied", { issue_id: "X-1" })]);
  assert.deepEqual(open(inbox), []);
});

test("Posteingang holt alle Freigabe-Eintraege, nicht nur ein Fenster der juengsten", () => {
  const args = inboxExportArgs({ auditDb: "/db", pubkeyFile: "/pub", anchorsFile: "/anker" });
  const value = (flag) => args[args.indexOf(flag) + 1];
  assert.equal(args[0], "audit-export");
  assert.equal(value("--limit"), "-1");
  assert.equal(value("--event-prefix"), "hitl_");
  assert.equal(value("--anchors"), "/anker");
});

test("ohne Ereignisfilter bleibt der Aufruf wie bisher", () => {
  const args = exportArgs({ auditDb: "/db", pubkeyFile: "/pub" }, 300);
  assert.deepEqual(args, ["audit-export", "--db", "/db", "--pubkey-file", "/pub", "--limit", "300"]);
});

test("eine Freigabe ohne passenden diff_hash zaehlt nicht", () => {
  const inbox = buildInbox([request("sha256:a"), ev("hitl_approved", { issue_id: "X-1" })]);
  assert.deepEqual([inbox.pending.length, inbox.decided.length], [1, 0]);
});
