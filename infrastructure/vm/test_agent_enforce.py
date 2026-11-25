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


class Capability(unittest.TestCase):
    """Frage nach der eigenen Rolle: Antwort ohne Modell und ohne Vorlage."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        (self.base / "inputs").mkdir()
        self.agent = load_agent(self.base)
        self.env = {"ADC_AUDIT_DB": str(self.base / "x.db"), "ADC_AUDIT_KEY_FILE": str(self.base / "k"),
                    "ADC_CORE_BIN": "/nonexistent/adc-core", "PAPERCLIP_RUN_ID": "t-run"}

    def run_role(self, role, text, answer="ok"):
        (self.base / "inputs" / "a.md").write_text(text)
        out = []
        r = mock.MagicMock()
        r.__enter__.return_value = r
        r.read.return_value = json.dumps({"response": answer}).encode()
        with mock.patch.dict(os.environ, self.env, clear=False), \
             mock.patch.object(sys, "argv", ["agent", "--role", role]), \
             mock.patch("urllib.request.urlopen", return_value=r) as urlopen, \
             mock.patch("builtins.print", side_effect=lambda *a, **k: out.append(a[0])):
            rc = self.agent.main()
        return rc, json.loads(out[-1]), urlopen

    def test_eigene_rolle_wird_ohne_modell_beantwortet(self):
        rc, info, urlopen = self.run_role("ceo", "Was kannst Du für mich tun?")
        self.assertEqual(rc, 0)
        self.assertEqual(info["class_reason"], "capability")
        self.assertEqual(info["data_class"], "Public")
        urlopen.assert_not_called()
        text = Path(info["out"]).read_text()
        self.assertIn("Entscheidungsvorlage", text)
        self.assertIn("Passkey", text)
        self.assertFalse((self.base / "inputs" / "a.md").exists())

    def test_kurze_anweisung_ist_kein_material(self):
        self.assertFalse(self.agent.looks_like_material(
            "Statusbericht: Bitte kurz zusammenfassen, welche Rolle das Second Brain hat."))
        self.assertTrue(self.agent.looks_like_material(
            "# Bericht\n- Umsatz 120k\n- Rechnungen 8\n- Risiko: zwei Schluesselpersonen\n"))

    def test_material_mit_dieser_wendung_bleibt_material(self):
        _, info, urlopen = self.run_role("ceo", "Was kannst du tun? " + "x " * 60)
        self.assertNotEqual(info.get("class_reason"), "capability")
        urlopen.assert_called_once()


if __name__ == "__main__":
    unittest.main()
