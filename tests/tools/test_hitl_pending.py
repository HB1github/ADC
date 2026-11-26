"""Welche Freigabe-Anfrage ist laut Audit-Export noch offen?"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from hitl_pending import pending


def events(*rows):
    return [{"seq": i, "event_type": t, "payload": {"issue_id": "X-1", **p}} for i, (t, p) in enumerate(rows, 1)]


def request(h):
    return ("hitl_request", {"diff_hash": h, "author": "agent:qm"})


def test_offene_anfrage():
    assert pending(events(request("sha256:a")), "X-1") == ("sha256:a", "agent:qm")


def test_fehlversuch_ist_keine_entscheidung():
    ev = events(request("sha256:a"), ("hitl_rejected", {"diff_hash": "sha256:a", "reason": "expired"}))
    assert pending(ev, "X-1") == ("sha256:a", "agent:qm")


@pytest.mark.parametrize("decision", ["hitl_approved", "hitl_denied"])
def test_entschieden(decision):
    with pytest.raises(LookupError, match="bereits entschieden"):
        pending(events(request("sha256:a"), (decision, {"diff_hash": "sha256:a"})), "X-1")


def test_entscheidung_gilt_nur_fuer_ihren_diff_hash():
    ev = events(request("sha256:a"), request("sha256:b"), ("hitl_approved", {"diff_hash": "sha256:b"}))
    assert pending(ev, "X-1")[0] == "sha256:a"


def test_altbestand_ohne_hash():
    with pytest.raises(LookupError, match="bereits entschieden"):
        pending(events(request("sha256:a"), ("hitl_denied", {})), "X-1")


def test_reihenfolge_der_eingabe_ist_egal():
    ev = events(request("sha256:a"), ("hitl_approved", {"diff_hash": "sha256:a"}))
    with pytest.raises(LookupError):
        pending(ev[::-1], "X-1")


def test_unbekannte_anfrage():
    with pytest.raises(LookupError, match="keine Anfrage"):
        pending(events(request("sha256:a")), "X-2")


def test_approval_without_a_hash_does_not_decide():
    ev = events(request("sha256:a"), ("hitl_approved", {}))
    assert pending(ev, "X-1")[0] == "sha256:a"
