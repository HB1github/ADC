import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import task_state as ts
import task_store as st

SHA = "sha256:" + "c" * 64


def make_task(task_id="t-1"):
    return ts.Task.from_dict({
        "task_id": task_id,
        "goal": "Zahlungsziel prüfen",
        "role": "finance",
        "class": "Confidential",
        "steps": [
            {"n": 1, "kind": "retrieve", "tool": "adc_brain_search", "status": "done", "outcome": "done"},
            {"n": 2, "kind": "draft", "status": "open"},
        ],
        "artifacts": [{"id": "art-1", "kind": "answer_draft", "sha256": SHA, "class": "Confidential"}],
    })


def test_anlegen_laden_und_auflisten(tmp_path):
    s = st.Store(tmp_path)
    t = s.create(make_task())
    assert s.load("t-1").goal == t.goal
    [summ] = s.list()
    assert summ.task_id == "t-1"
    assert summ.state == "planning"
    assert summ.open_steps == 1


def test_doppeltes_anlegen_wird_abgelehnt(tmp_path):
    s = st.Store(tmp_path)
    s.create(make_task())
    with pytest.raises(st.StoreError, match="existiert schon"):
        s.create(make_task())


def test_speichern_und_wiederaufnahme(tmp_path):
    s = st.Store(tmp_path)
    t = s.create(make_task())
    t.complete_step(2, artifact="art-1")
    s.save(t)
    loaded, nxt = s.resume("t-1")
    assert loaded.state == "done"
    assert nxt is None


def test_ungueltige_id_wird_abgelehnt(tmp_path):
    s = st.Store(tmp_path)
    for bad in ("../x", "a/b", "", ".", "x" * 81, "-f"):
        with pytest.raises(st.StoreError):
            s.load(bad)


def test_unbekannte_aufgabe_ist_kein_leerer_zustand(tmp_path):
    with pytest.raises(st.StoreError, match="nicht gefunden"):
        st.Store(tmp_path).load("gibt-es-nicht")


def test_kaputte_datei_wird_gemeldet(tmp_path):
    s = st.Store(tmp_path)
    s.create(make_task())
    (tmp_path / "t-1" / "task.json").write_text("{kaputt")
    with pytest.raises(st.StoreError, match="unlesbar"):
        s.load("t-1")


def test_save_auf_unbekannte_aufgabe_wird_abgelehnt(tmp_path):
    with pytest.raises(st.StoreError, match="existiert nicht"):
        st.Store(tmp_path).save(make_task())


def test_ereignisse_werden_angehaengt(tmp_path):
    s = st.Store(tmp_path)
    s.create(make_task())
    s.append_event("t-1", "user_said", {"text": "Prüfe Nord GmbH"})
    evs = list(s.events("t-1"))
    assert [e["kind"] for e in evs] == ["task_created", "user_said"]
    assert evs[1]["payload"]["text"] == "Prüfe Nord GmbH"


def test_kaputtes_ereignis_wird_gemeldet(tmp_path):
    s = st.Store(tmp_path)
    s.create(make_task())
    with open(tmp_path / "t-1" / "events.jsonl", "a", encoding="utf-8") as f:
        f.write("{kaputt\n")
    with pytest.raises(st.StoreError, match="unlesbar"):
        list(s.events("t-1"))


def test_list_ueberspringt_kaputte_aufgaben(tmp_path):
    s = st.Store(tmp_path)
    s.create(make_task("t-1"))
    s.create(make_task("t-2"))
    (tmp_path / "t-2" / "task.json").write_text("{}")
    assert [x.task_id for x in s.list()] == ["t-1"]


def test_leeres_verzeichnis_liefert_leere_liste(tmp_path):
    assert st.Store(tmp_path / "fehlt").list() == []


def test_zustand_steht_lesbar_in_der_datei(tmp_path):
    s = st.Store(tmp_path)
    s.create(make_task())
    raw = json.loads((tmp_path / "t-1" / "task.json").read_text())
    assert raw["class"] == "Confidential"
    assert raw["steps"][0]["tool"] == "adc_brain_search"
