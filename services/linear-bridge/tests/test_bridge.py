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

    def approved_issues(self):
        return {p["issue_id"] for p in self.events("hitl_approved")}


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

    def test_linear_has_no_approval_path(self):
        """ADR-0035 (E7-a): freigegeben wird nur im Plugin bzw. per Token mit adc-core, nie ueber Linear."""
        for obj in (bridge.Gateway, bridge.Audit, bridge.RemoteAudit):
            for name in ("approve", "submit_for_hitl"):
                self.assertFalse(hasattr(obj, name), f"{obj.__name__}.{name}")
        for command in (["approve", "HAK-99", "--token-file", "x"], ["submit", "HAK-99", "--diff-hash", HASH, "--author", "a"]):
            with mock.patch("sys.stderr"), self.assertRaises(SystemExit) as e:
                bridge.main(command)
            self.assertEqual(e.exception.code, 2)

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
class AuditWithRealCore(unittest.TestCase):
    """Wegwerf-Schluessel zur Laufzeit: die Mutationen ergeben eine pruefbare Kette."""

    def test_chain_verifies_after_mutations(self):
        with tempfile.TemporaryDirectory() as d:
            p = lambda n: os.path.join(d, n)
            key = seed()
            for name, value in (("audit.key", key), ("audit.pub", core("pubkey", "--key-stdin", stdin=key).stdout)):
                with open(p(name), "w") as f:
                    f.write(value)
            gw = bridge.Gateway(FakeLinear(), bridge.Audit(CORE, p("audit.db"), p("audit.key")))
            gw.comment("HAK-99", "x")
            gw.set_status("HAK-99", "In Review")
            r = core("verify", "--db", p("audit.db"), "--pubkey-file", p("audit.pub"))
            self.assertEqual(r.returncode, 0, r.stderr)


class ApprovalSettings(unittest.TestCase):
    def build(self, **extra):
        with tempfile.NamedTemporaryFile("w", suffix=".key") as key:
            key.write("lin_api_dummy")
            key.flush()
            env = {"ADC_AUDIT_DB": "/db", "ADC_AUDIT_KEY_FILE": "/k", "ADC_AUDIT_PUBKEY_FILE": "/p"}
            return bridge.build({**env, "LINEAR_KEY_FILE": key.name, **extra})[1]

    def test_both_settings_or_none(self):
        self.assertIsNone(self.build().approvals)
        both = self.build(ADC_APPROVERS_FILE="/a", ADC_APPROVALS_FROM="7")
        self.assertEqual(both.approvals, ("/a", 7))
        for extra in ({"ADC_APPROVERS_FILE": "/a"}, {"ADC_APPROVALS_FROM": "7"},
                      {"ADC_APPROVERS_FILE": "/a", "ADC_APPROVALS_FROM": "heute"}):
            with self.subTest(extra=extra), self.assertRaises(bridge.GatewayError):
                self.build(**extra)

    def test_unusable_verification_is_fail_closed(self):
        audit = bridge.RemoteAudit("core", "/db", "/k", "/p", approvals=("/a", 1))
        for code, out in ((2, ""), (0, "not JSON"), (0, "{}"),
                          (1, '{"ok":false,"error":"bad signature at seq 1","approved":[],"violations":[]}')):
            result = subprocess.CompletedProcess([], code, out, "")
            with self.subTest(out=out), mock.patch("subprocess.run", return_value=result), \
                    self.assertRaises(bridge.AuditError):
                audit.approved_issues()


@needs_core
class ApprovalsWithRealCore(unittest.TestCase):
    """B5: ab dem Stichtag zaehlt nur eine Freigabe, deren Nachweis `adc-core` bestaetigt."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.p = lambda name: os.path.join(d.name, name)
        audit_seed, self.hakan = seed(), seed()
        for name, text in (("audit.key", audit_seed),
                           ("audit.pub", core("pubkey", "--key-stdin", stdin=audit_seed).stdout)):
            with open(self.p(name), "w") as f:
                f.write(text)
        trusted = core("pubkey", "--key-stdin", stdin=self.hakan).stdout.strip()
        with open(self.p("approvers.json"), "w") as f:
            json.dump({"rp_id": "localhost", "origin": "http://localhost:3100",
                       "approvers": {"hakan": {"ed25519": trusted}}}, f)

    def approve(self, issue, signer):
        chain = ["--db", self.p("audit.db"), "--audit-key-file", self.p("audit.key")]
        rq = json.loads(core("hitl-request", *chain, "--id", issue, "--author", "agent:qm", "--action", "a",
                             "--class", "Internal", "--tier", "T0", "--policy", "p").stdout)
        token = core("sign-approval", "--issue", issue, "--diff-hash", rq["diff_hash"], "--approver", "hakan",
                     "--ttl-secs", "900", "--key-stdin", stdin=signer).stdout
        pub = core("pubkey", "--key-stdin", stdin=signer).stdout.strip()
        r = core("approve", *chain, "--approver-pubkey", pub, "--issue", issue, "--diff-hash", rq["diff_hash"],
                 "--token-stdin", stdin=token)
        self.assertEqual(r.returncode, 0, r.stderr)

    def audits(self, cutoff):
        args = (CORE, self.p("audit.db"), self.p("audit.key"), self.p("audit.pub"))
        approvals = (self.p("approvers.json"), cutoff) if cutoff else None
        return [kind(*args, approvals=approvals) for kind in (bridge.Audit, bridge.RemoteAudit)]

    def test_only_verified_approvals_count_after_the_cutoff(self):
        self.approve("ALT-1", seed())       # Eintraege 1, 2: vor dem Stichtag
        self.approve("HAK-1", self.hakan)   # 3, 4
        self.approve("HAK-2", seed())       # 5, 6: fremder Schluessel
        for audit in self.audits(3):
            with self.subTest(audit=type(audit).__name__), mock.patch("sys.stderr") as err:
                self.assertEqual(audit.approved_issues(), {"ALT-1", "HAK-1"})
                self.assertIn("invalid_signature", "".join(c.args[0] for c in err.write.call_args_list))
        for audit in self.audits(None):
            self.assertEqual(audit.approved_issues(), {"ALT-1", "HAK-1", "HAK-2"})

    def test_poll_alerts_on_a_linear_approval_with_an_unverified_proof(self):
        self.approve("HAK-99", seed())
        with mock.patch("sys.stderr"):
            _, anomalies = bridge.poll_once(FakeLinear(state=bridge.APPROVED), self.audits(1)[0], None, set())
        self.assertEqual(anomalies, ["HAK-99"])


if __name__ == "__main__":
    unittest.main()
