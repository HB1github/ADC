#!/usr/bin/env python3
"""Tests fuer adc_mcp_server.py (stdio, Fake-Broker, Fake-adc-core)."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parent / "adc_mcp_server.py"


class FakeBroker(threading.Thread):
    """Nimmt Verbindungen an, merkt sich jede Anfrage und antwortet mit `reply`."""

    def __init__(self, path, reply):
        super().__init__(daemon=True)
        self.path = path
        self.reply = reply
        self.requests = []
        self.ready = threading.Event()
        self._sock = socket.socket(socket.AF_UNIX)
        self._sock.bind(str(path))
        self._sock.listen(8)
        self._sock.settimeout(5)

    def run(self):
        self.ready.set()
        while True:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                return
            with conn:
                line = conn.makefile().readline()
                if not line:
                    continue
                self.requests.append(json.loads(line))
                conn.sendall((json.dumps(self.reply) + "\n").encode())

    def stop(self):
        self._sock.close()


class McpTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.sock = self.dir / "broker.sock"
        self.broker = FakeBroker(self.sock, {"ok": True, "hits": [
            {"path": "second-brain/a.md", "heading": "H", "class": "Internal",
             "score": 0.9, "text": "Inhalt"}]})
        self.broker.start()
        self.broker.ready.wait(2)
        roles = self.dir / "roles.json"
        roles.write_text(json.dumps({"roles": {"research_innovation": {
            "clearance": "Internal", "active": True, "tools": {
                "adc-db.vector_search": "read", "obsidian.read_note": "read",
                "adc_classify": "read"}}}}))
        tools = self.dir / "tools.json"
        tools.write_text(json.dumps({"version": 1, "tools": {
            "adc_brain_search": {"kind": "read", "risk": "low", "approval": False,
                                 "aliases": ["brain.search", "adc-db.vector_search"]},
            "adc_brain_read": {"kind": "read", "risk": "low", "approval": False,
                               "aliases": ["brain.read", "obsidian.read_note"]},
            "adc_classify": {"kind": "read", "risk": "low", "approval": False, "aliases": []},
        }}))
        self.tools_file = tools
        self.env = {
            **os.environ,
            "ADC_BRAIN_SOCKET": str(self.sock),
            "ADC_ROLES_FILE": str(roles),
            "ADC_TOOLS_FILE": str(tools),
            "ADC_MCP_ROLE": "research_innovation",
            "ADC_MCP_RUN_ID": "test-run",
            "ADC_AUDIT_DB": str(self.dir / "audit.db"),
            "ADC_AUDIT_KEY_FILE": str(self.dir / "audit.key"),
        }
        self.proc = None

    def tearDown(self):
        if self.proc:
            self.proc.stdin.close()
            self.proc.wait(5)
        self.broker.stop()
        self.tmp.cleanup()

    def start(self, **env):
        self.proc = subprocess.Popen(
            [sys.executable, str(SERVER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, env={**self.env, **env})
        return self.proc

    def rpc(self, method, params=None, mid=1):
        msg = {"jsonrpc": "2.0", "id": mid, "method": method}
        if params is not None:
            msg["params"] = params
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def test_initialize_and_tools_list(self):
        self.start()
        r = self.rpc("initialize", {"protocolVersion": "2026-07-28", "capabilities": {},
                                    "clientInfo": {"name": "t", "version": "1"}})
        self.assertEqual(r["result"]["protocolVersion"], "2026-07-28")
        self.assertEqual(r["result"]["serverInfo"]["name"], "adc-core-mcp")
        names = {t["name"] for t in self.rpc("tools/list")["result"]["tools"]}
        self.assertEqual(names, {"adc_brain_search", "adc_brain_read", "adc_classify"})

    def test_brain_search_uses_environment_not_arguments(self):
        self.start()
        r = self.rpc("tools/call", {"name": "adc_brain_search",
                                    "arguments": {"query": "frage", "k": 2,
                                                  "role": "admin", "class": "Secret"}})
        self.assertFalse(r["result"]["isError"])
        self.assertIn("second-brain/a.md", r["result"]["content"][0]["text"])
        req = self.broker.requests[0]
        self.assertEqual(req["tool"], "brain.search")
        self.assertEqual(req["role"], "research_innovation")
        self.assertEqual(req["class"], "Internal")
        self.assertEqual(req["run_id"], "test-run")
        self.assertEqual(req["k"], 2)

    def test_max_class_caps_role_clearance(self):
        self.start(ADC_MCP_MAX_CLASS="Public")
        self.rpc("tools/call", {"name": "adc_brain_search", "arguments": {"query": "q"}})
        self.assertEqual(self.broker.requests[0]["class"], "Public")

    def test_unknown_role_is_denied(self):
        self.start(ADC_MCP_ROLE="does_not_exist")
        r = self.rpc("tools/call", {"name": "adc_brain_search", "arguments": {"query": "q"}})
        self.assertTrue(r["result"]["isError"])
        self.assertEqual(self.broker.requests, [])

    def test_broker_denial_is_reported_as_error(self):
        self.broker.reply = {"ok": False, "error": "denied:class_too_high"}
        self.start()
        r = self.rpc("tools/call", {"name": "adc_brain_read", "arguments": {"path": "x.md"}})
        self.assertTrue(r["result"]["isError"])
        self.assertIn("denied", r["result"]["content"][0]["text"])

    def test_classify_without_audit_context_is_denied(self):
        self.start(ADC_AUDIT_DB="", ADC_AUDIT_KEY_FILE="")
        r = self.rpc("tools/call", {"name": "adc_classify", "arguments": {"text": "hallo"}})
        self.assertTrue(r["result"]["isError"])
        self.assertIn("classify_unavailable", r["result"]["content"][0]["text"])

    def test_classify_uses_core_cli(self):
        core = self.dir / "fake-core"
        core.write_text("#!/usr/bin/env python3\nimport sys\nsys.stdin.read()\n"
                        "print('{\"class\": \"Confidential\", \"reason\": \"rule_conf\"}')\n")
        core.chmod(0o755)
        self.start(ADC_CORE_BIN=str(core))
        r = self.rpc("tools/call", {"name": "adc_classify", "arguments": {"text": "Gehalt"}})
        self.assertFalse(r["result"]["isError"])
        self.assertIn("Confidential", r["result"]["content"][0]["text"])

    def test_tools_list_filters_by_rolle(self):
        roles = self.dir / "roles.json"
        roles.write_text(json.dumps({"roles": {"research_innovation": {
            "clearance": "Internal", "active": True,
            "tools": {"adc_classify": "read"}}}}))
        self.start()
        names = {t["name"] for t in self.rpc("tools/list")["result"]["tools"]}
        self.assertEqual(names, {"adc_classify"})

    def test_tool_not_in_role_is_denied(self):
        roles = self.dir / "roles.json"
        roles.write_text(json.dumps({"roles": {"research_innovation": {
            "clearance": "Internal", "active": True,
            "tools": {"adc_classify": "read"}}}}))
        self.start()
        r = self.rpc("tools/call", {"name": "adc_brain_search", "arguments": {"query": "q"}})
        self.assertTrue(r["result"]["isError"])
        self.assertIn("tool_not_in_role", r["result"]["content"][0]["text"])
        self.assertEqual(self.broker.requests, [])

    def test_missing_registry_is_denied(self):
        self.start(ADC_TOOLS_FILE=str(self.dir / "fehlt.json"))
        r = self.rpc("tools/call", {"name": "adc_brain_search", "arguments": {"query": "q"}})
        self.assertTrue(r["result"]["isError"])
        self.assertIn("tools_registry_missing", r["result"]["content"][0]["text"])
        self.assertEqual(self.broker.requests, [])

    def test_inactive_role_is_denied(self):
        roles = self.dir / "roles.json"
        roles.write_text(json.dumps({"roles": {"research_innovation": {
            "clearance": "Internal", "active": False,
            "tools": {"adc-db.vector_search": "read"}}}}))
        self.start()
        r = self.rpc("tools/call", {"name": "adc_brain_search", "arguments": {"query": "q"}})
        self.assertTrue(r["result"]["isError"])
        self.assertIn("role_inactive", r["result"]["content"][0]["text"])

    def test_unknown_method(self):
        self.start()
        r = self.rpc("resources/list")
        self.assertEqual(r["error"]["code"], -32601)

    def test_invalid_arguments_are_errors(self):
        self.start()
        r = self.rpc("tools/call", {"name": "adc_brain_search", "arguments": {}})
        self.assertTrue(r["result"]["isError"])
        self.assertEqual(self.broker.requests, [])


if __name__ == "__main__":
    unittest.main()
