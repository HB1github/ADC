import { test } from "node:test";
import assert from "node:assert/strict";
import { boardColumns } from "../dist/ui/board-logic.js";

const item = (issue_id, status, decided_ts = null) => ({ issue_id, diff_hash: "h" + issue_id, status, decided_ts });
const inbox = (verify, decided) => ({ verify, pending: [item("1", "offen")], decided });

test("Spalten kommen aus der Kette", () => {
  const c = boardColumns(inbox({ ok: true, entries: 3, anchors: null, error: null },
    [item("2", "freigegeben", 20), item("3", "abgelehnt", 30)]));
  assert.deepEqual(c.counts, { offen: 1, freigabe: 1, ablehnung: 1 });
  assert.equal(c.freigabe[0].issue_id, "2");
  assert.equal(c.ablehnung[0].issue_id, "3");
});

test("unbekannter Status landet in keiner Spalte", () => {
  const c = boardColumns(inbox({ ok: true, entries: 1, anchors: null, error: null }, [item("4", "offen")]));
  assert.deepEqual(c.counts, { offen: 1, freigabe: 0, ablehnung: 0 });
});

test("ohne verifizierte Kette gesperrt (fail-closed)", () => {
  assert.equal(boardColumns(inbox({ ok: false, entries: 3, anchors: null, error: "hash_mismatch" }, [])).locked, true);
  assert.equal(boardColumns(inbox(null, [])).locked, true);
  assert.equal(boardColumns(inbox(undefined, [])).locked, true);
  assert.equal(boardColumns(inbox({ ok: true, entries: 3, anchors: null, error: null }, [])).locked, false);
});
