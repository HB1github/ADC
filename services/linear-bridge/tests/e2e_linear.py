#!/usr/bin/env python3
"""E2E gegen den Sandbox-Workspace (Team HAK) mit Dummy-Issue.

Env wie bridge.py (LINEAR_KEY_FILE, ADC_CORE_BIN, ADC_AUDIT_DB, ADC_AUDIT_KEY_FILE).
Legt ein Issue an (kein Loeschen), kommentiert, setzt Status und prueft, dass `Approved` nicht setzbar ist.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import bridge


def main():
    linear, audit, gw = bridge.build()
    body = "## Zweck\nE2E-Test (Dummy, keine Realdaten)\n\n## Risiko\nrisk:low\n"
    issue = gw.create_issue("[E2E] Bridge Dummy", body, ["role:dev", "risk:low"])
    ident = linear.issue(issue["identifier"])["identifier"]
    print("created", ident)
    gw.set_status(ident, "In Progress")
    gw.set_status(ident, bridge.AWAITING)
    inbox, anomalies = bridge.poll_once(linear, audit, gw, set())
    assert ident in [i["issue"] for i in inbox] and not anomalies, (inbox, anomalies)
    print("OK poll    inbox enthaelt", ident)
    try:
        gw.set_status(ident, "Approved")
    except bridge.Denied as e:
        print(f"OK denied  direct Approved: {e}")
    else:
        sys.exit("FAIL: Approved war setzbar")
    gw.comment(ident, "E2E fertig", role="bridge")


if __name__ == "__main__":
    main()
