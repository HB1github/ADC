"""Tests fuer adc_audited_run.py (Fake-Agent, kein Ollama). Braucht ADC_CORE_BIN (Release-Binary)."""
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = os.environ.get("ADC_CORE_BIN", "adc-core")
FAKE = '''import json,sys,os
open(os.environ["FAKE_OUT"],"w").write("antwort")
if os.environ.get("FAKE_FAIL"): sys.exit(3)
if os.environ.get("FAKE_SKIP"):
    print(json.dumps({"role":"qm","skipped":"no_inputs"})); sys.exit(0)
print(json.dumps({"role":"qm","model":"m","endpoint":"e","prompt_sha256":"a"*64,"response_sha256":"b"*64,"data_class":"Internal","tier":"T0","out":os.environ["FAKE_OUT"]}))
'''


class T(unittest.TestCase):
    def setUp(self):
        if shutil.which(CORE) is None and not Path(CORE).exists():
            self.skipTest(f"adc-core fehlt ({CORE}); ADC_CORE_BIN auf das Binary setzen")
        self.d = Path(tempfile.mkdtemp())
        (self.d / "fake.py").write_text(FAKE)
        (self.d / "key").write_text(os.urandom(32).hex())
        self.db = self.d / "audit.db"
        self.pub = subprocess.run([CORE, "pubkey"], input=(self.d / "key").read_text(), capture_output=True, text=True, check=False).stdout.strip()
        self.env = {**os.environ, "ADC_AUDIT_DB": str(self.db), "ADC_AUDIT_KEY_FILE": str(self.d / "key"),
                    "ADC_CORE_BIN": CORE, "ADC_AGENT": str(self.d / "fake.py"), "FAKE_OUT": str(self.d / "out.md")}

    def run_wrapper(self, **extra):
        return subprocess.run([sys.executable, str(HERE / "adc_audited_run.py"), "--role", "qm"],
                              env={**self.env, **extra}, capture_output=True, text=True, check=False)

    def verify(self):
        return subprocess.run([CORE, "verify", "--db", str(self.db), "--pubkey", self.pub], capture_output=True, text=True, check=False).returncode

    def test_run_has_three_entries_and_verifies(self):
        self.assertEqual(self.run_wrapper().returncode, 0)
        ev = [r[0] for r in sqlite3.connect(self.db).execute("select event_type from audit order by seq")]
        self.assertEqual(ev, ["run_start", "model_call", "run_end"])
        self.assertEqual(self.verify(), 0)

    def test_skipped_run_without_inputs_has_no_model_call(self):
        self.assertEqual(self.run_wrapper(FAKE_SKIP="1").returncode, 0)
        ev = [r[0] for r in sqlite3.connect(self.db).execute("select event_type from audit order by seq")]
        self.assertEqual(ev, ["run_start", "run_end"])
        self.assertEqual(self.verify(), 0)

    def test_failed_run_is_audited(self):
        self.assertEqual(self.run_wrapper(FAKE_FAIL="1").returncode, 3)
        ev = [r[0] for r in sqlite3.connect(self.db).execute("select event_type from audit order by seq")]
        self.assertEqual(ev, ["run_start", "run_failed"])
        self.assertEqual(self.verify(), 0)

    def test_tamper_detected(self):
        self.run_wrapper()
        c = sqlite3.connect(self.db)
        c.execute("drop trigger audit_no_update")
        c.execute("update audit set payload=replace(payload,'Internal','Public') where seq=2")
        c.commit()
        self.assertEqual(self.verify(), 1)


if __name__ == "__main__":
    unittest.main()
