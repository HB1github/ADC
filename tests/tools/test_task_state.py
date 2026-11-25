import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import task_state as ts

SHA = "sha256:" + "b" * 64


def art(id="art-1", kind="answer_draft", cls="Confidential", sha=SHA):
    return {"id": id, "kind": kind, "sha256": sha, "class": cls}


def base(**over):
    d = {
        "task_id": "t-1",
        "goal": "Zahlungsziel Nord GmbH bewerten",
        "role": "finance",
        "class": "Confidential",
        "steps": [
            {"n": 1, "kind": "retrieve", "tool": "adc_brain_search", "status": "done", "outcome": "done", "hits": 3},
            {"n": 2, "kind": "decide", "status": "open"},
            {"n": 3, "kind": "draft", "status": "open"},
            {"n": 4, "kind": "approve", "status": "open"},
        ],
        "artifacts": [art()],
    }
    d.update(over)
    return d


def test_gueltige_aufgabe_und_naechster_schritt():
    t = ts.Task.from_dict(base())
    assert t.state == "planning"
    assert t.next_open().n == 2


def test_fortschritt_bis_zur_freigabe():
    t = ts.Task.from_dict(base())
    t.complete_step(2, note="Abweichung 14 vs 30 Tage")
    assert t.state == "running"
    t.complete_step(3, artifact="art-1")
    assert t.state == "awaiting_approval"
    assert t.next_open().kind == "approve"


def test_done_verlangt_abgeschlossene_freigabe():
    t = ts.Task.from_dict(base())
    t.complete_step(2)
    t.complete_step(3, artifact="art-1")
    t.complete_step(4)
    assert t.state == "done"
    assert t.to_dict()["steps"][-1]["outcome"] == "done"


def test_freigabe_uebersprungen_ist_erlaubt_aber_dokumentiert():
    t = ts.Task.from_dict(base())
    t.complete_step(2)
    t.complete_step(3, artifact="art-1")
    t.complete_step(4, outcome="skipped", note="unter 1000 EUR, keine Freigabe noetig")
    assert t.state == "done"


def test_reihenfolge_wird_erzwungen():
    t = ts.Task.from_dict(base())
    with pytest.raises(ts.TaskError, match="Reihenfolge"):
        t.complete_step(3, artifact="art-1")


def test_doppelter_abschluss_ist_ein_fehler():
    t = ts.Task.from_dict(base())
    with pytest.raises(ts.TaskError, match="schon abgeschlossen"):
        t.complete_step(1)


def test_abbruch_braucht_grund_und_beendet():
    t = ts.Task.from_dict(base())
    with pytest.raises(ts.TaskError, match="Grund"):
        t.abort("  ")
    t.abort("Wareneingang fehlt")
    assert t.state == "aborted"
    assert t.abort_reason == "Wareneingang fehlt"
    with pytest.raises(ts.TaskError):
        t.complete_step(2)


def test_eskalation_ohne_artefakt_ist_gueltig():
    t = ts.Task.from_dict(base(artifacts=[]))
    t.escalate("Betrag ueber Limit, Entscheidung Finance-Leitung")
    assert t.state == "escalated"


def test_artefakt_darf_nicht_hoeher_eingestuft_sein():
    with pytest.raises(ts.TaskError, match="hoeher eingestuft"):
        ts.Task.from_dict(base(artifacts=[art(cls="Restricted")]))


def test_artefakt_ohne_hash_ist_ungueltig():
    with pytest.raises(ts.TaskError, match="sha256"):
        ts.Task.from_dict(base(artifacts=[art(sha="")]))


def test_unbekannte_klasse_ist_fail_closed():
    with pytest.raises(ts.TaskError, match="unbekannte Klasse"):
        ts.Task.from_dict(base(**{"class": "Geheim"}))
    with pytest.raises(ts.TaskError):
        ts.rank("Geheim")


def test_awaiting_approval_ohne_offenen_freigabeschritt_ist_ungueltig():
    with pytest.raises(ts.TaskError, match="awaiting_approval"):
        ts.Task.from_dict(base(state="awaiting_approval", steps=[{"n": 1, "kind": "draft", "status": "open"}]))


def test_done_ohne_artefakt_ist_ungueltig():
    d = base(artifacts=[], state="done")
    d["steps"] = [{"n": 1, "kind": "decide", "status": "done", "outcome": "done"}]
    with pytest.raises(ts.TaskError, match="Artefakt"):
        ts.Task.from_dict(d)


def test_wiederaufnahme_nach_abbruch_liest_offenen_schritt():
    t = ts.Task.from_dict(base())
    t.complete_step(2)
    wieder = ts.Task.from_dict(t.to_dict())
    assert wieder.state == "running"
    assert wieder.next_open().n == 3


def test_roundtrip_ist_stabil():
    t = ts.Task.from_dict(base())
    once = t.to_dict()
    twice = ts.Task.from_dict(once).to_dict()
    assert once == twice


def test_werkzeug_pflicht_bei_erledigtem_leseschritt():
    with pytest.raises(ts.TaskError, match="Werkzeug fehlt"):
        ts.Task.from_dict(base(steps=[{"n": 1, "kind": "retrieve", "status": "done", "outcome": "done"}]))
