"""Kleine Hilfe fuer die Sprachprobe: Text -> Klasse ueber adc-core (schreibt in die Messkette `eval/`, nie in die Produktion).

Wird von `tools/voice-test.sh` in die VM kopiert und dort aufgerufen. Trennt die
Klasse vom Transkript, damit man beides einzeln sieht.
"""
import json
import os
import subprocess
import sys

home = os.path.expanduser("~/adc-wp1b")
with open(sys.argv[1], encoding="utf-8") as fh:
    text = fh.read()
r = subprocess.run(
    [home + "/bin/adc-core", "classify", "--db", home + "/eval/audit.db",
     "--audit-key-file", home + "/eval/audit.key", "--actor", "voice-test",
     "--ollama", "http://10.0.2.100:11434"],
    input=text, capture_output=True, text=True, timeout=180, check=False,
)
if r.returncode != 0:
    print("FEHLER beim Klassifizieren:", r.stderr.strip()[:200])
    sys.exit(2)
d = json.loads(r.stdout)
print(json.dumps({"class": d["class"], "reason": d["reason"]}, ensure_ascii=False))
