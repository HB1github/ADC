"""Test fuer rotate_board_password.py gegen einen Mini-Server (keine echte Instanz, keine echten Passwoerter)."""
import http.server
import json
import os
import subprocess
import sys
import threading
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "rotate_board_password.py"


def server(state):
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            code = 200
            if self.path.endswith("sign-in/email"):
                code = 200 if body["password"] == state["pw"] else 401
            elif self.path.endswith("change-password"):
                if body["currentPassword"] != state["pw"] or state.get("fail"):
                    code = 400
                else:
                    state["pw"] = body["newPassword"]
            self.send_response(code)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class T(unittest.TestCase):
    def run_script(self, state, stdin):
        srv = server(state)
        env = {**os.environ, "ADC_PAPERCLIP_URL": f"http://127.0.0.1:{srv.server_port}"}
        p = subprocess.run([sys.executable, str(SCRIPT)], input=stdin, capture_output=True, text=True, env=env, check=False)
        srv.shutdown()
        return p

    def test_rotation_prints_only_new_password_and_changes_it(self):
        state = {"pw": "alt-passwort-123"}
        p = self.run_script(state, "alt-passwort-123\n")
        self.assertEqual(p.returncode, 0)
        self.assertEqual(state["pw"], p.stdout)
        self.assertNotEqual(p.stdout, "alt-passwort-123")
        self.assertGreaterEqual(len(p.stdout), 34)
        self.assertNotIn(p.stdout, p.stderr)
        self.assertNotIn("alt-passwort-123", p.stderr)

    def test_wrong_old_password_changes_nothing_and_prints_nothing(self):
        state = {"pw": "alt-passwort-123"}
        p = self.run_script(state, "falsch\n")
        self.assertEqual(p.returncode, 1)
        self.assertEqual((p.stdout, state["pw"]), ("", "alt-passwort-123"))

    def test_failed_change_keeps_old_password(self):
        state = {"pw": "alt-passwort-123", "fail": True}
        p = self.run_script(state, "alt-passwort-123\n")
        self.assertEqual(p.returncode, 1)
        self.assertEqual(state["pw"], "alt-passwort-123")
        self.assertIn("alte Passwort gilt weiter", p.stderr)

    def test_missing_input_fails(self):
        self.assertEqual(self.run_script({"pw": "x"}, "").returncode, 1)


if __name__ == "__main__":
    unittest.main()
