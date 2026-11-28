// Gemeinsamer Testvektor mit adc-core (ADR-0035): beide Seiten muessen dieselben Challenge-Bytes erzeugen.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { challengeFor, verifyAssertion } from "../src/webauthn.ts";

const v = JSON.parse(readFileSync(new URL("../../../services/adc-core/tests/fixtures/passkey_vector.json", import.meta.url)));

test("Testvektor passt zu webauthn.ts", () => {
  assert.equal(challengeFor(v), v.challenge);
  const a = v.assertion;
  const assertion = { authenticatorData: a.authenticator_data, clientDataJSON: a.client_data_json, signature: a.signature };
  assert.equal(verifyAssertion({ publicKeySpki: v.spki, rpId: v.rp_id, origin: v.origin, challenge: v.challenge, assertion }).ok, true);
});
