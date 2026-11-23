"""Tests fuer den Second-Brain-Kontext im Agenten (kein Ollama, kein adc-core; Broker-Socket als Attrappe)."""
import json
import os
import socket
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from test_agent_enforce import load_agent


class FakeBroker:
    """Unix-Socket-Attrappe: beantwortet eine Anfrage mit fester Antwort und merkt sich die Anfrage."""

    def __init__(self, reply):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "b.sock")
        self.reply, self.seen = reply, []
        self.srv = socket.socket(socket.AF_UNIX)
        self.srv.bind(self.path)
        self.srv.listen(1)
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        conn, _ = self.srv.accept()
        with conn:
            self.seen.append(json.loads(conn.makefile().readline()))
            conn.sendall((json.dumps(self.reply) + "\n").encode())
        self.srv.close()


HIT = {"path": "10-Operations/kaffee.md", "heading": "Kaffee", "class": "Internal", "score": 0.5, "text": "Der Kaffee kommt montags."}


class T(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        (self.base / "inputs").mkdir()
        (self.base / "inputs" / "a.md").write_text("Interne Notiz.")
        self.agent = load_agent(self.base)
        self.env = {"ADC_AUDIT_DB": str(self.base / "x.db"), "ADC_AUDIT_KEY_FILE": str(self.base / "k"),
                    "ADC_CORE_BIN": "/nonexistent/adc-core", "PAPERCLIP_RUN_ID": "t-run"}

    def run_agent(self, env, classify=("Internal", "internal_confirmed")):
        sent, out = [], []
        resp = mock.MagicMock()
        resp.__enter__.return_value = resp

        def fake_urlopen(req, timeout=0):
            sent.append(json.loads(req.data))
            return resp

        with mock.patch.dict(os.environ, {**self.env, **env}, clear=False), \
             mock.patch.object(sys, "argv", ["agent", "--role", "research"]), \
             mock.patch("urllib.request.urlopen", side_effect=fake_urlopen), \
             mock.patch("json.load", return_value={"response": "Antwort"}), \
             mock.patch.object(self.agent, "classify_prompt", return_value=classify), \
             mock.patch("builtins.print", side_effect=lambda *a, **k: out.append(a[0])):
            rc = self.agent.main()
        return rc, sent, json.loads(out[-1]) if out else None

    def test_without_socket_nothing_changes(self):
        rc, sent, info = self.run_agent({"ADC_BRAIN_SOCKET": ""})
        self.assertFalse(rc)
        self.assertNotIn("Wissensbasis", sent[0]["prompt"])
        self.assertEqual((info["sources"], info["context_class"], info["brain_error"]), ([], None, None))

    def test_marker_disables_second_brain_and_is_consumed(self):
        marker = self.base / "inputs" / "KEIN_SECOND_BRAIN"
        marker.write_text("")
        b = FakeBroker({"ok": True, "hits": [HIT]})
        rc, sent, info = self.run_agent({"ADC_BRAIN_SOCKET": b.path})
        self.assertFalse(rc)
        self.assertEqual(b.seen, [])
        self.assertNotIn("Wissensbasis", sent[0]["prompt"])
        self.assertEqual(info["brain_error"], "disabled_by_task")
        self.assertFalse(marker.exists())

    def test_role_id_and_role_clearance_are_sent_to_the_broker(self):
        roles = self.base / "roles.json"
        roles.write_text(json.dumps({"version": 1, "roles": {"research_innovation": {"clearance": "Public"}}}))
        b = FakeBroker({"ok": True, "hits": []})
        rc, _, _ = self.run_agent({"ADC_BRAIN_SOCKET": b.path, "ADC_ROLES_FILE": str(roles), "ADC_BRAIN_CLASS": "Confidential"})
        self.assertFalse(rc)
        self.assertEqual((b.seen[0]["role"], b.seen[0]["class"]), ("research_innovation", "Public"))

    def test_unreadable_roles_file_falls_back_to_lowest_class(self):
        b = FakeBroker({"ok": True, "hits": []})
        self.run_agent({"ADC_BRAIN_SOCKET": b.path, "ADC_ROLES_FILE": "/nonexistent/roles.json"})
        self.assertEqual(b.seen[0]["class"], "Public")

    def test_hits_become_context_with_sources_and_class_limit(self):
        b = FakeBroker({"ok": True, "hits": [HIT]})
        rc, sent, info = self.run_agent({"ADC_BRAIN_SOCKET": b.path, "ADC_BRAIN_CLASS": "Internal"})
        self.assertFalse(rc)
        self.assertIn("[Quelle: 10-Operations/kaffee.md", sent[0]["prompt"])
        self.assertIn("Der Kaffee kommt montags.", sent[0]["prompt"])
        self.assertEqual(b.seen[0]["tool"], "brain.search")
        self.assertEqual(b.seen[0]["class"], "Internal")
        self.assertEqual(info["sources"], ["10-Operations/kaffee.md"])
        self.assertIn("Wissensquellen: 10-Operations/kaffee.md", (self.base / "out" / "research-t-run.md").read_text())

    def test_context_class_raises_data_class_and_tier_stays_local(self):
        conf = {**HIT, "path": "02-Finance/budget.md", "class": "Confidential"}
        b = FakeBroker({"ok": True, "hits": [HIT, conf]})
        rc, _, info = self.run_agent({"ADC_BRAIN_SOCKET": b.path}, classify=("Internal", "internal_confirmed"))
        self.assertFalse(rc)
        self.assertEqual(info["context_class"], "Confidential")
        self.assertEqual((info["data_class"], info["class_reason"], info["tier"]), ("Confidential", "context_class", "T0"))

    def test_broker_denial_runs_without_context(self):
        b = FakeBroker({"ok": False, "error": "denied:class_too_high"})
        rc, sent, info = self.run_agent({"ADC_BRAIN_SOCKET": b.path})
        self.assertFalse(rc)
        self.assertNotIn("Wissensbasis", sent[0]["prompt"])
        self.assertEqual(info["brain_error"], "denied:class_too_high")

    def test_unreachable_broker_runs_without_context(self):
        rc, sent, info = self.run_agent({"ADC_BRAIN_SOCKET": "/nonexistent/b.sock"})
        self.assertFalse(rc)
        self.assertNotIn("Wissensbasis", sent[0]["prompt"])
        self.assertEqual(info["brain_error"], "brain_unreachable")

    def test_secret_class_from_classifier_still_blocks(self):
        b = FakeBroker({"ok": True, "hits": [HIT]})
        rc, sent, _ = self.run_agent({"ADC_BRAIN_SOCKET": b.path}, classify=("Secret", "rule_secret"))
        self.assertEqual(rc, 3)
        self.assertEqual(sent, [])


if __name__ == "__main__":
    unittest.main()
