"""tools/h6-approve.sh mit nachgebildetem ssh: was wird in der VM aufgerufen?"""
import json
import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "h6-approve.sh"
FAKE_SSH = """#!/usr/bin/env bash
cmd="${@: -1}"
echo "$cmd" >> "$FAKE_DIR/calls"
case "$cmd" in
  *audit-export*) cat "$FAKE_DIR/export.json" ;;
  *sign-approval*) echo '{}' ;;
  *"adc-core approve "*) if [ -e "$FAKE_DIR/approved" ]; then echo 'REJECTED: replay' >&2; exit 1; fi; touch "$FAKE_DIR/approved" ;;
esac
"""


def run(tmp_path, issue, *args):
    (tmp_path / "ssh").write_text(FAKE_SSH)
    (tmp_path / "ssh").chmod(0o755)
    (tmp_path / "seed").write_text("00" * 32)
    request = {"seq": 1, "event_type": "hitl_request",
               "payload": {"issue_id": issue, "diff_hash": "sha256:ab", "author": "agent:qm"}}
    (tmp_path / "export.json").write_text(json.dumps({"verify": {"ok": True}, "events": [request]}))
    env = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "FAKE_DIR": str(tmp_path),
           "SEED": str(tmp_path / "seed")}
    p = subprocess.run(["bash", str(SCRIPT), issue, *args], env=env, capture_output=True, text=True, check=False)
    calls = tmp_path / "calls"
    return p, calls.read_text().splitlines() if calls.exists() else []


def test_author_comes_from_the_chain_not_from_the_caller(tmp_path):
    p, calls = run(tmp_path, "HAK-1")
    assert p.returncode == 0, p.stdout + p.stderr
    approvals = [c for c in calls if "adc-core approve " in c]
    assert len(approvals) == 2  # Freigabe und Replay-Probe
    assert not any("--author" in c for c in approvals)


def test_resume_request_is_not_spent_in_the_terminal(tmp_path):
    p, calls = run(tmp_path, "control:resume:a1:00ff")
    assert p.returncode == 2
    assert "--nur-token" in p.stderr
    assert calls == []


def test_resume_request_gets_a_token_for_the_browser(tmp_path):
    p, calls = run(tmp_path, "control:resume:a1:00ff", "--nur-token")
    assert p.returncode == 0, p.stdout + p.stderr
    assert not any("adc-core approve " in c for c in calls)
