#!/usr/bin/env python3
"""Idempotentes Linear-Setup (Sandbox-Workspace, Team HAK): Status, Labels, Issue-Template.

Legt nur fehlende Objekte an; loescht/aendert nichts Bestehendes. Jede Anlage wird (falls
ADC_AUDIT_DB gesetzt ist) als signierter Audit-Eintrag festgehalten. `--dry-run` listet nur.
"""
import argparse
import json
import os
import sys

from bridge import Audit, Linear, load_key

STATES = [  # (Name, Typ, Farbe) laut research/04 §4.2
    ("Awaiting HITL", "started", "#f2994a"),
    ("Approved", "started", "#27ae60"),
    ("Merged/Released", "started", "#5e6ad2"),
    ("Blocked", "started", "#eb5757"),
    ("Rejected", "canceled", "#95a2b3"),
]
ROLES = ["ceo", "finance", "dev", "qm", "test", "pm", "ops", "security", "knowledge", "research"]
DOMAINS = ["platform", "content", "sales", "security"]
LABELS = (
    [("hitl:" + n, "#f2994a") for n in ("none", "required", "pending", "approved", "rejected")]
    + [("risk:" + n, "#eb5757") for n in ("low", "med", "high", "critical")]
    + [("role:" + n, "#5e6ad2") for n in ROLES]
    + [("domain:" + n, "#4cb782") for n in DOMAINS]
    + [("reviewer:" + n, "#26b5ce") for n in ("qm", "security", "hakan")]
)
TEMPLATE_NAME = "ADC HITL-Freigabe"
TEMPLATE_BODY = """## Zweck
(1-2 Saetze, Verweise statt Inhalt; keine Secrets/Kundendaten)

## Risiko
risk:low | med | high | critical, Begruendung:

## Kosten
(Tokens/Geld/Zeit)

## Rollback-Plan
(Schritte oder Verweis)

## Freigabe
Autor: agent:<rolle>
Reviewer:
ADC-Approval-ID:
Diff-Hash: sha256:<hex>
"""


def run(linear, audit, dry):
    team = linear.team()
    tid, made = team["id"], []

    def create(kind, name, query, inp):
        if dry:
            made.append(f"would create {kind} {name}")
            return
        if audit:
            audit.append("linear_setup", "setup", {"kind": kind, "name": name, "phase": "intent"})
        linear.gql(query, {"in": inp})
        if audit:
            audit.append("linear_setup", "setup", {"kind": kind, "name": name, "phase": "done"})
        made.append(f"created {kind} {name}")

    have_s = {s["name"] for s in team["states"]["nodes"]}
    for name, typ, color in STATES:
        if name not in have_s:
            create("state", name, "mutation($in:WorkflowStateCreateInput!){"
                   "workflowStateCreate(input:$in){success}}",
                   {"teamId": tid, "name": name, "type": typ, "color": color})
    have_l = {s["name"] for s in team["labels"]["nodes"]}
    for name, color in LABELS:
        if name not in have_l:
            create("label", name, "mutation($in:IssueLabelCreateInput!){"
                   "issueLabelCreate(input:$in){success}}",
                   {"teamId": tid, "name": name, "color": color})
    have_t = linear.gql("query($t:String!){team(id:$t){templates{nodes{name}}}}",
                        {"t": tid})["team"]["templates"]["nodes"]
    if TEMPLATE_NAME not in {t["name"] for t in have_t}:
        create("template", TEMPLATE_NAME,
               "mutation($in:TemplateCreateInput!){templateCreate(input:$in){success}}",
               {"teamId": tid, "type": "issue", "name": TEMPLATE_NAME,
                "templateData": json.dumps({"title": "[HITL] ", "description": TEMPLATE_BODY})})
    return made


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    env = os.environ
    linear = Linear(load_key(env["LINEAR_KEY_FILE"]), env.get("LINEAR_TEAM_KEY", "HAK"))
    audit = None
    if env.get("ADC_AUDIT_DB"):
        audit = Audit(env.get("ADC_CORE_BIN", "adc-core"), env["ADC_AUDIT_DB"],
                      env["ADC_AUDIT_KEY_FILE"])
    made = run(linear, audit, args.dry_run)
    print("\n".join(made) or "nothing to do (already set up)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
