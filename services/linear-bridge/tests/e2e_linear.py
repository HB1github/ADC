#!/usr/bin/env python3
"""E2E gegen den Sandbox-Workspace (Team HAK) mit Dummy-Issue und Wegwerf-Schluesseln.

Env wie bridge.py (LINEAR_KEY_FILE, ADC_CORE_BIN, ADC_AUDIT_DB, ADC_AUDIT_KEY_FILE); der Approver-
Public-Key wird zur Laufzeit aus einem Wegwerf-Seed erzeugt, nie Hakans echter Schluessel.
Legt ein Issue an (kein Loeschen), setzt Awaiting HITL -> Approved nur per Token.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import bridge

CORE = os.environ["ADC_CORE_BIN"]


def core(*a, stdin=None):
    return subprocess.run([CORE, *a], input=stdin, capture_output=True, text=True, check=False)


def token(seed, issue, diff):
    r = core("sign-approval", "--issue", issue, "--diff-hash", diff, "--approver", "hakan",
             "--ttl-secs", "600", "--key-stdin", stdin=seed)
    assert r.returncode == 0, r.stderr
    return r.stdout


def expect_denied(label, fn):
    try:
        fn()
    except bridge.Denied as e:
        print(f"OK denied  {label}: {e}")
        return
    sys.exit(f"FAIL {label}: wurde nicht abgelehnt")


def main():
    linear, audit, gw = bridge.build()
    throwaway = os.urandom(32).hex()
    with tempfile.TemporaryDirectory() as d:
        pub = os.path.join(d, "approver.pub")
        with open(pub, "w") as f:
            f.write(core("pubkey", "--key-stdin", stdin=throwaway).stdout)
        gw.pubkey_file = pub
        diff = "sha256:" + bridge.sha256("dummy diff " + os.urandom(4).hex())
        body = (
            "## Zweck\nE2E-Test HITL (Dummy, keine Realdaten)\n\n## Risiko\nrisk:low\n\n"
            "## Kosten\n0\n\n## Rollback-Plan\nIssue ignorieren\n\n## Freigabe\n"
            f"Autor: agent:dev\nDiff-Hash: `{diff}`\n")
        issue = gw.create_issue("[E2E] HITL Dummy", body, ["role:dev", "risk:low", "hitl:required"])
        ident = linear.issue(issue["identifier"])["identifier"]
        print("created", ident)
        gw.set_status(ident, "In Progress")
        gw.submit_for_hitl(ident, diff, "agent:dev")
        inbox, anomalies = bridge.poll_once(linear, audit, gw, set())
        assert ident in [i["issue"] for i in inbox] and not anomalies, (inbox, anomalies)
        print("OK poll    inbox enthaelt", ident)

        expect_denied("direct Approved", lambda: gw.set_status(ident, "Approved"))
        agent_seed = Path(os.environ["ADC_AUDIT_KEY_FILE"]).read_text().strip()
        expect_denied("Selbstfreigabe (Agent-Key)",
                      lambda: gw.approve(ident, token(agent_seed, ident, diff)))
        expect_denied("falscher Diff-Hash",
                      lambda: gw.approve(ident, token(throwaway, ident, "sha256:" + "00" * 32)))
        assert linear.issue(ident)["state"]["name"] == bridge.AWAITING
        tok = token(throwaway, ident, diff)
        gw.approve(ident, tok)
        assert linear.issue(ident)["state"]["name"] == bridge.APPROVED
        print("OK approve Awaiting HITL -> Approved mit gueltigem Token")
        linear_state = linear.issue(ident)["state"]["name"]
        gw.comment(ident, f"E2E fertig, Status {linear_state}", role="bridge")
        expect_denied("Replay", lambda: audit.approve(pub, "hakan", ident, diff, "agent:dev", tok))
        inbox, anomalies = bridge.poll_once(linear, audit, gw, set())
        assert not anomalies, anomalies
        print("OK poll    keine Anomalien")


if __name__ == "__main__":
    main()
