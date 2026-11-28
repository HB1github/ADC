#!/usr/bin/env python3
"""Gibt `diff_hash author` der offenen Anfrage aus; liest den Export von `adc-core audit-export` von stdin.

Aufruf: adc-core audit-export ... --limit -1 --event-prefix hitl_ | tools/hitl_pending.py <issue_id>
Gleiche Zuordnung wie im Plugin (`inbox.ts`): `hitl_rejected` ist ein Fehlversuch, keine Entscheidung.
"""
import json
import sys


def pending(events: list[dict], issue: str) -> tuple[str, str]:
    requests: dict[str, str] = {}
    open_hashes: list[str] = []
    for e in sorted(events, key=lambda x: x["seq"]):
        p = e["payload"]
        if p.get("issue_id") != issue:
            continue
        if e["event_type"] == "hitl_request":
            requests[p["diff_hash"]] = p["author"]
            if p["diff_hash"] not in open_hashes:
                open_hashes.append(p["diff_hash"])
        elif e["event_type"] in ("hitl_approved", "hitl_denied"):
            # Nur Ablehnungen im Altbestand kommen ohne diff_hash; eine Freigabe muss passen.
            any_hash = (None,) if e["event_type"] == "hitl_denied" else ()
            hit = next((h for h in open_hashes if p.get("diff_hash") in (*any_hash, h)), None)
            if hit:
                open_hashes.remove(hit)
    if not requests:
        raise LookupError(f"keine Anfrage {issue} in der Kette")
    if not open_hashes:
        raise LookupError(f"{issue} ist bereits entschieden")
    return open_hashes[-1], requests[open_hashes[-1]]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    export = json.load(sys.stdin)
    if not export["verify"]["ok"]:
        sys.exit(f"Audit-Kette nicht verifiziert: {export['verify']['error']}")
    try:
        print(*pending(export["events"], sys.argv[1]))
    except LookupError as e:
        sys.exit(str(e))
