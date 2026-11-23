#!/usr/bin/env python3
"""Audit-Wrapper um den process-Adapter-Aufruf (AK8, WP1 Iteration 2).

Schreibt je Lauf signierte Eintraege via `adc-core audit-append`:
run_start, model_call (nur Modell/Klasse/Tier/Hashes), run_end bzw. run_failed.
Nie Klartext von Prompt/Antwort. Fail-closed: scheitert run_start, startet der Agent nicht.

Env: ADC_AUDIT_DB, ADC_AUDIT_KEY_FILE (Seed-Hex; nur Wegwerf-Schluessel in der VM),
     ADC_CORE_BIN (Default adc-core), ADC_AGENT (Default: adc_ollama_agent.py neben diesem Skript).
Aufruf (Paperclip process-Adapter): adc_audited_run.py --role research|qm
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = os.environ.get("ADC_CORE_BIN", "adc-core")
DB = os.environ["ADC_AUDIT_DB"]
KEY = os.environ["ADC_AUDIT_KEY_FILE"]
AGENT = Path(os.environ.get("ADC_AGENT", HERE / "adc_ollama_agent.py"))


def append(event, actor, payload):
    subprocess.run([CORE, "audit-append", "--db", DB, "--audit-key-file", KEY,
                    "--event-type", event, "--actor", actor, "--payload", json.dumps(payload, sort_keys=True)],
                   check=True, stdout=subprocess.DEVNULL)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    args = sys.argv[1:]
    role = args[args.index("--role") + 1] if "--role" in args else "unknown"
    actor = f"agent:{role}"
    run = os.environ.get("PAPERCLIP_RUN_ID", time.strftime("%Y%m%dT%H%M%S"))
    env = {**os.environ, "PAPERCLIP_RUN_ID": run}
    append("run_start", actor, {"run_id": run, "role": role, "agent_sha256": sha(AGENT.read_bytes())})
    t0 = time.time()
    p = subprocess.run([sys.executable, str(AGENT), *args], env=env, capture_output=True, text=True, check=False)
    sys.stderr.write(p.stderr)
    sys.stdout.write(p.stdout)
    secs = round(time.time() - t0, 1)
    try:
        info = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        info = None
    if p.returncode != 0 or not info or "blocked" in info:
        append("run_failed", actor, {"run_id": run, "exit": p.returncode, "secs": secs,
                                     "reason": info.get("blocked") if isinstance(info, dict) else None,
                                     "stderr_sha256": sha(p.stderr.encode())})
        return p.returncode or 1
    if info.get("skipped"):  # z. B. Chat-Nachricht ohne Eingabedateien: kein Modellaufruf
        append("run_end", actor, {"run_id": run, "exit": 0, "secs": secs, "skipped": info["skipped"]})
        return 0
    append("model_call", actor, {"run_id": run, "model": info["model"], "endpoint": info["endpoint"],
                                 "data_class": info["data_class"], "class_reason": info.get("class_reason"), "tier": info["tier"],
                                 "prompt_sha256": info["prompt_sha256"], "response_sha256": info["response_sha256"]})
    append("run_end", actor, {"run_id": run, "exit": 0, "secs": secs, "out_sha256": sha(Path(info["out"]).read_bytes())})
    return 0


if __name__ == "__main__":
    sys.exit(main())
