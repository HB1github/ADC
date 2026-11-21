import { test } from "node:test";
import assert from "node:assert/strict";
import { can, capabilities, denyReason, roleOf } from "../dist/humanroles.js";

const cfg = { allowedUserIds: "adm1, adm2", operatorUserIds: "op1" };
const user = (id) => ({ type: "user", userId: id });

test("Rollen aus der Konfiguration", () => {
  assert.equal(roleOf(cfg, "adm1"), "admin");
  assert.equal(roleOf(cfg, "adm2"), "admin");
  assert.equal(roleOf(cfg, "op1"), "operator");
  assert.equal(roleOf(cfg, "irgendwer"), "viewer");
  assert.equal(roleOf(cfg, null), "viewer");
  assert.equal(roleOf({ allowedUserIds: "adm1", operatorUserIds: "adm1" }, "adm1"), "admin", "Admin gewinnt");
});

test("Matrix: viewer nichts, operator nur risikosenkend, admin alles", () => {
  const acts = ["pause", "deny", "kill-switch", "approve", "resume", "passkey"];
  assert.deepEqual(acts.filter((a) => can("viewer", a)), []);
  assert.deepEqual(acts.filter((a) => can("operator", a)), ["pause", "deny", "kill-switch"]);
  assert.deepEqual(acts.filter((a) => can("admin", a)), acts);
});

test("denyReason: Gruende je Rolle und sicherer Standard", () => {
  assert.equal(denyReason(cfg, user("adm1"), "approve"), null);
  assert.equal(denyReason(cfg, user("op1"), "pause"), null);
  assert.equal(denyReason(cfg, user("op1"), "approve"), "role_insufficient");
  assert.equal(denyReason(cfg, user("op1"), "resume"), "role_insufficient");
  assert.equal(denyReason(cfg, user("viewer9"), "pause"), "user_not_allowed");
  assert.equal(denyReason(cfg, { type: "agent", userId: null }, "pause"), "not_a_board_user");
  assert.equal(denyReason(cfg, { type: "user", userId: null }, "pause"), "not_a_board_user");
  assert.equal(denyReason({ operatorUserIds: "op1" }, user("op1"), "pause"), "allowedUserIds_not_configured", "ohne Admins alles gesperrt");
});

test("capabilities fuer die UI", () => {
  assert.deepEqual(capabilities("operator"), { role: "operator", pause: true, deny: true, killSwitch: true, approve: false, resume: false, passkey: false });
});
