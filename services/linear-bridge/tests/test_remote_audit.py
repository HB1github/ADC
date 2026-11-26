"""Tests fuer den Host-Betrieb der Bridge (Audit in der VM per SSH-Wrapper): ohne adc-core, ohne Netz."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import bridge


class T(unittest.TestCase):
    def test_remote_events_filter_by_type(self):
        out = json.dumps({"events": [{"event_type": "hitl_approved", "payload": {"issue_id": "HAK-1"}},
                                     {"event_type": "run_end", "payload": {}},
                                     {"event_type": "hitl_approved", "payload": {"issue_id": "HAK-2"}}],
                          "verify": {"ok": True, "entries": 3}})
        a = bridge.RemoteAudit("core", "/db", "/key", "/pub")
        with mock.patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, out, "")) as run:
            self.assertEqual(a.events("hitl_approved"), [{"issue_id": "HAK-1"}, {"issue_id": "HAK-2"}])
        self.assertIn("audit-export", run.call_args.args[0])
        self.assertIn("--pubkey-file", run.call_args.args[0])

    def test_export_timeout_is_configurable(self):
        out = json.dumps({"events": [], "verify": {"ok": True, "entries": 0}})
        a = bridge.RemoteAudit("core", "/db", "/key", "/pub", timeout=900)
        with mock.patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, out, "")) as run:
            a.events("hitl_approved")
        self.assertEqual(run.call_args.kwargs["timeout"], 900)
        # Ein zu kurzer Timeout war die Ursache des Dauerneustarts: er muss deutlich ueber 84 s liegen.
        self.assertGreater(bridge.RemoteAudit("core", "/db", "/key", "/pub").timeout, 120)

    def test_remote_events_fail_closed(self):
        a = bridge.RemoteAudit("core", "/db", "/key", "/pub")
        with mock.patch("subprocess.run", return_value=subprocess.CompletedProcess([], 255, "", "ssh: fehler")), \
                self.assertRaises(bridge.AuditError):
            a.events("hitl_approved")

    def test_remote_events_reject_invalid_export_even_with_zero_exit_status(self):
        audit = bridge.RemoteAudit("core", "/db", "/key", "/pub")
        for output in ("not JSON", '{"verify":{"ok":false,"entries":0},"events":[]}',
                       '{"verify":{"ok":true,"entries":1},"events":[]}'):
            result = subprocess.CompletedProcess([], 0, output, "")
            with self.subTest(output=output), mock.patch("subprocess.run", return_value=result), \
                    self.assertRaises(bridge.AuditError):
                audit.events("hitl_approved")

    def test_build_uses_remote_audit_when_configured(self):
        d = Path(tempfile.mkdtemp())
        key = d / "k"
        key.write_text("lin_api_dummy")
        env = {"LINEAR_KEY_FILE": str(key), "ADC_AUDIT_REMOTE": "1", "ADC_CORE_BIN": "core", "ADC_AUDIT_DB": "/db",
               "ADC_AUDIT_KEY_FILE": "/k", "ADC_AUDIT_PUBKEY_FILE": "/p"}
        _, audit, _ = bridge.build(env)
        self.assertIsInstance(audit, bridge.RemoteAudit)


if __name__ == "__main__":
    unittest.main()
