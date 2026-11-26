import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import bridge

CORE = os.environ.get("ADC_CORE_BIN")
needs_core = unittest.skipUnless(CORE and os.path.exists(CORE), "ADC_CORE_BIN (adc-core) fehlt")
HASH = "sha256:" + "ab" * 32


def seed():
    return os.urandom(32).hex()


def core(*args, stdin=None):
    return subprocess.run([CORE, *args], input=stdin, capture_output=True, text=True, check=False)


class FakeLinear:
    def __init__(self, state="In Progress", description=""):
        self.i = {"id": "uuid-1", "identifier": "HAK-99", "title": "t", "description": description,
                  "state": {"name": state}, "labels": {"nodes": []}, "creator": {"displayName": "x"}}
        self.writes = []

    def issue(self, ident):
        return self.i

    def issues(self, names):
        return [self.i] if self.i["state"]["name"] in names else []

    def create_comment(self, issue_id, body):
        self.writes.append(("comment", body))

    def update_issue(self, issue_id, state=None, add_labels=(), remove_labels=()):
        self.writes.append(("update", state, tuple(add_labels)))
        if state:
            self.i["state"]["name"] = state


class FakeAudit:
    def __init__(self, fail=False):
        self.entries, self.fail = [], fail

    def append(self, event, actor, payload):
        if self.fail:
            raise bridge.AuditError("down")
        self.entries.append((event, payload))

    def events(self, t):
        return [p for e, p in self.entries if e == t]


class NetworkFailures(unittest.TestCase):
    """Ein Aussetzer bei Linear darf den Dienst nicht beenden; Audit-Fehler bleiben fail-closed."""

    def test_network_errors_become_linear_errors(self):
        lin = bridge.Linear("lin_api_x", url="http://linear.invalid")
        for error in (TimeoutError("read timed out"), bridge.urllib.error.URLError("down"),
                      bridge.http.client.IncompleteRead(b"")):
            with mock.patch.object(bridge.urllib.request, "urlopen", side_effect=error), \
                    self.assertRaises(bridge.LinearError):
                lin.gql("query{x}")

    def test_unusable_answers_become_linear_errors(self):
        lin = bridge.Linear("lin_api_x", url="http://linear.invalid")
        for body in (b"<html>502</html>", b"{}"):
            answer = mock.MagicMock()
            answer.__enter__.return_value.read.return_value = body
            with mock.patch.object(bridge.urllib.request, "urlopen", return_value=answer), \
                    self.assertRaises(bridge.LinearError):
                lin.gql("query{x}")

    def poll(self, outcomes, *args):
        sleeps = []

        def sleep(seconds):
            sleeps.append(seconds)
            if len(sleeps) >= len(outcomes):
                raise KeyboardInterrupt

        with mock.patch.object(bridge, "build", return_value=(None, None, None)), \
                mock.patch.object(bridge, "poll_once", side_effect=outcomes) as once, \
                mock.patch.object(bridge.time, "sleep", sleep), \
                mock.patch.dict(os.environ, {"ADC_BRIDGE_STATE": ""}), mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            try:
                return bridge.main(["poll", *args]), once.call_count
            except KeyboardInterrupt:
                return "laeuft weiter", once.call_count

    def test_poll_loop_survives_a_linear_outage(self):
        self.assertEqual(self.poll([bridge.LinearError("down"), ([], [])]), ("laeuft weiter", 2))

    def test_poll_loop_still_stops_on_audit_errors(self):
        self.assertEqual(self.poll([bridge.AuditError("down"), ([], [])]), (2, 1))

    def test_single_poll_reports_the_outage(self):
        self.assertEqual(self.poll([bridge.LinearError("down")], "--once"), (2, 1))


class GatewayPolicy(unittest.TestCase):
    def test_every_mutation_is_audited_before_and_after(self):
        lin, aud = FakeLinear(), FakeAudit()
        gw = bridge.Gateway(lin, aud)
        gw.comment("HAK-99", "hallo")
        gw.set_status("HAK-99", "In Review")
        phases = [(e, p["op"], p["phase"]) for e, p in aud.entries]
        self.assertEqual(phases, [("linear_mutation", "comment", "intent"),
                                  ("linear_mutation", "comment", "done"),
                                  ("linear_mutation", "status", "intent"),
                                  ("linear_mutation", "status", "done")])
        self.assertNotIn("hallo", json.dumps(aud.entries))  # nur Hash, kein Klartext

    def test_audit_failure_blocks_mutation(self):
        lin = FakeLinear()
        gw = bridge.Gateway(lin, FakeAudit(fail=True))
        with self.assertRaises(bridge.AuditError):
            gw.comment("HAK-99", "x")
        self.assertEqual(lin.writes, [])

    def test_approved_and_done_not_settable_directly(self):
        lin, aud = FakeLinear(state=bridge.AWAITING), FakeAudit()
        gw = bridge.Gateway(lin, aud)
        for s in ("Approved", "Done", "Canceled", "Merged/Released"):
            with self.assertRaises(bridge.Denied):
                gw.set_status("HAK-99", s)
        self.assertEqual(lin.writes, [])
        self.assertTrue(all(p["phase"] == "denied" for _, p in aud.entries))

    def test_approve_without_submit_or_wrong_state_denied(self):
        gw = bridge.Gateway(FakeLinear(state="In Progress"), FakeAudit())
        with self.assertRaises(bridge.Denied):
            gw.approve("HAK-99", "{}")
        gw = bridge.Gateway(FakeLinear(state=bridge.AWAITING), FakeAudit())
        with self.assertRaises(bridge.Denied):
            gw.approve("HAK-99", "{}")

    def test_poll_flags_manual_approved_without_token(self):
        lin, aud = FakeLinear(state=bridge.APPROVED), FakeAudit()
        gw = bridge.Gateway(lin, aud)
        inbox, anomalies = bridge.poll_once(lin, aud, gw, set())
        self.assertEqual((inbox, anomalies), ([], ["HAK-99"]))
        self.assertIn("reconcile_alert", [e for e, _ in aud.entries])
        self.assertEqual(sum(1 for w in lin.writes if w[0] == "comment"), 1)

    def test_poll_lists_awaiting_hitl(self):
        lin = FakeLinear(state=bridge.AWAITING, description=f"Diff-Hash: `{HASH}`")
        inbox, anomalies = bridge.poll_once(lin, FakeAudit(), None, set())
        self.assertEqual(inbox[0]["diff_hash"], HASH)
        self.assertEqual(anomalies, [])

    def test_poll_records_alert_only_after_success_and_reuses_state(self):
        lin, aud = FakeLinear(state=bridge.APPROVED), FakeAudit()
        gw = bridge.Gateway(lin, aud)
        alerted = set()
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "alerts.json")
            with mock.patch.object(gw, "comment", side_effect=bridge.GatewayError("offline")), \
                    self.assertRaises(bridge.GatewayError):
                bridge.poll_once(lin, aud, gw, alerted, path)
            self.assertEqual(alerted, set())
            self.assertFalse(os.path.exists(path))
            bridge.poll_once(lin, aud, gw, alerted, path)
            with open(path, encoding="utf-8") as saved:
                bridge.poll_once(lin, aud, gw, set(json.load(saved)), path)
        self.assertEqual(sum(1 for w in lin.writes if w[0] == "comment"), 1)

    def test_key_loader_uses_only_lin_api_line(self):
        with tempfile.NamedTemporaryFile("w", suffix=".tok") as f:
            f.write("other\nlin_api_dummy123\nthird\n")
            f.flush()
            self.assertEqual(bridge.load_key(f.name), "lin_api_dummy123")


@needs_core
class ApproveWithRealCore(unittest.TestCase):
    """Wegwerf-Schluessel zur Laufzeit; adc-core prueft Signatur, Hash, Replay, Selbstfreigabe."""

    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        p = lambda n: os.path.join(self.d.name, n)
        self.hakan, agent = seed(), seed()
        with open(p("audit.key"), "w") as f:
            f.write(agent)
        with open(p("approver.pub"), "w") as f:
            f.write(core("pubkey", "--key-stdin", stdin=self.hakan).stdout)
        self.agent_seed = agent
        self.audit = bridge.Audit(CORE, p("audit.db"), p("audit.key"))
        self.lin = FakeLinear(state="In Progress")
        self.gw = bridge.Gateway(self.lin, self.audit, p("approver.pub"))
        self.gw.submit_for_hitl("HAK-99", HASH, "agent:dev")
        self.p = p

    def tearDown(self):
        self.d.cleanup()

    def token(self, key, diff=HASH, issue="HAK-99"):
        r = core("sign-approval", "--issue", issue, "--diff-hash", diff, "--approver", "hakan",
                 "--ttl-secs", "600", "--key-stdin", stdin=key)
        self.assertEqual(r.returncode, 0)
        return r.stdout

    def test_valid_token_approves_once_then_replay_denied(self):
        tok = self.token(self.hakan)
        self.gw.approve("HAK-99", tok)
        self.assertEqual(self.lin.i["state"]["name"], bridge.APPROVED)
        self.lin.i["state"]["name"] = bridge.AWAITING
        with self.assertRaises(bridge.Denied):
            self.gw.approve("HAK-99", tok)

    def test_agent_self_approval_denied(self):
        with self.assertRaises(bridge.Denied):
            self.gw.approve("HAK-99", self.token(self.agent_seed))
        self.assertEqual(self.lin.i["state"]["name"], bridge.AWAITING)

    def test_wrong_diff_hash_denied(self):
        with self.assertRaises(bridge.Denied):
            self.gw.approve("HAK-99", self.token(self.hakan, diff="sha256:" + "cd" * 32))
        self.assertEqual(self.lin.i["state"]["name"], bridge.AWAITING)

    def test_human_author_equal_approver_denied(self):
        self.lin.i["state"]["name"] = "In Progress"
        self.gw.submit_for_hitl("HAK-99", HASH, "hakan")
        with self.assertRaises(bridge.Denied):
            self.gw.approve("HAK-99", self.token(self.hakan))

    def test_chain_verifies_after_all_mutations(self):
        self.gw.approve("HAK-99", self.token(self.hakan))
        pub = core("pubkey", "--key-stdin", stdin=self.agent_seed).stdout
        with open(self.p("audit.pub"), "w") as f:
            f.write(pub)
        r = core("verify", "--db", self.p("audit.db"), "--pubkey-file", self.p("audit.pub"))
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
