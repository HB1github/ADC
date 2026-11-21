"""Tests fuer den Enforce-Modus des Agenten (kein Ollama, kein adc-core noetig)."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent


def load_agent(base):
    os.environ["ADC_WP6_DIR"] = str(base)
    spec = importlib.util.spec_from_file_location("adc_ollama_agent_t", HERE / "adc_ollama_agent.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class T(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        (self.base / "inputs").mkdir()
        (self.base / "inputs" / "a.md").write_text("Interne Notiz.")
        self.agent = load_agent(self.base)
        self.env = {"ADC_AUDIT_DB": str(self.base / "x.db"), "ADC_AUDIT_KEY_FILE": str(self.base / "k"),
                    "ADC_CORE_BIN": "/nonexistent/adc-core", "PAPERCLIP_RUN_ID": "t-run"}

    def run_main(self, env, classify=None):
        out = []
        with mock.patch.dict(os.environ, env, clear=False), \
             mock.patch.object(sys, "argv", ["agent", "--role", "qm"]), \
             mock.patch("urllib.request.urlopen") as urlopen, \
             mock.patch("builtins.print", side_effect=lambda *a, **k: out.append(a[0])):
            if classify is not None:
                with mock.patch.object(self.agent, "classify_prompt", return_value=classify):
                    rc = self.agent.main()
            else:
                rc = self.agent.main()
        return rc, out, urlopen

    def test_classify_failure_is_restricted_fail_closed(self):
        with mock.patch.dict(os.environ, self.env, clear=False):
            self.assertEqual(self.agent.classify_prompt("x", "r", "qm"), ("Restricted", "classify_failed"))

    def test_secret_is_blocked_before_model_call(self):
        rc, out, urlopen = self.run_main(self.env, classify=("Secret", "rule_secret"))
        self.assertEqual(rc, 3)
        self.assertEqual(json.loads(out[-1]), {"blocked": "blocked_secret"})
        urlopen.assert_not_called()

    def test_missing_classification_blocks_in_enforce(self):
        env = {**self.env, "ADC_AUDIT_DB": ""}
        rc, out, urlopen = self.run_main(env)
        self.assertEqual(rc, 4)
        self.assertEqual(json.loads(out[-1]), {"blocked": "classify_unavailable"})
        urlopen.assert_not_called()

    def test_enforce_off_does_not_block(self):
        r = mock.MagicMock()
        r.__enter__.return_value = r
        r.read.return_value = json.dumps({"response": "ok"}).encode()
        with mock.patch.dict(os.environ, {**self.env, "ADC_CLASSIFY_ENFORCE": "0", "ADC_AUDIT_DB": ""}, clear=False), \
             mock.patch.object(sys, "argv", ["agent", "--role", "qm"]), \
             mock.patch("urllib.request.urlopen", return_value=r) as urlopen, \
             mock.patch("json.load", return_value={"response": "ok"}), \
             mock.patch("builtins.print"):
            rc = self.agent.main()
        self.assertFalse(rc)
        urlopen.assert_called_once()


if __name__ == "__main__":
    unittest.main()
