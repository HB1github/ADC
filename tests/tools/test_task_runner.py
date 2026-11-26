import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import task_runner as tr
import task_state as ts
import task_store as st

SHA = "sha256:" + "d" * 64


class FakeClient:
    def __init__(self, answer="Treffer A\n\nTreffer B", fail=None):
        self.answer = answer
        self.fail = fail
        self.calls = []

    def call(self, name, arguments):
        self.calls.append((name, arguments))
        if self.fail:
            raise tr.McpError(self.fail)
        return self.answer


def task(steps, task_id="t-1"):
    return ts.Task.from_dict({
        "task_id": task_id,
        "goal": "Zahlungsziel Nord GmbH prüfen",
        "role": "finance",
        "class": "Confidential",
        "steps": steps,
        "artifacts": [{"id": "art-1", "kind": "answer_draft", "sha256": SHA, "class": "Confidential"}],
    })


def retrieve_then_draft():
    return task([
        {"n": 1, "kind": "retrieve", "status": "open", "note": "Nord GmbH Zahlungsziel"},
        {"n": 2, "kind": "draft", "status": "open"},
    ])


def test_retrieve_schritt_wird_ausgefuehrt_und_gespeichert(tmp_path):
    store = st.Store(tmp_path)
    store.create(retrieve_then_draft())
    client = FakeClient()
    r = tr.run_step(store, client, "t-1")
    assert r["reason"] == "ok"
    assert client.calls == [("adc_brain_search", {"query": "Nord GmbH Zahlungsziel", "k": 5})]
    loaded = store.load("t-1")
    assert loaded.steps[0].status == "done"
    assert loaded.steps[0].hits == 2
    assert loaded.steps[0].tool == "adc_brain_search"


def test_lauf_stoppt_am_schritt_der_ein_modell_braucht(tmp_path):
    store = st.Store(tmp_path)
    store.create(retrieve_then_draft())
    reports = tr.run_until_blocked(store, FakeClient(), "t-1")
    assert [r["reason"] for r in reports] == ["ok", "needs_model"]
    assert reports[-1]["step"] == 2


def test_freigabeschritt_haelt_an_ohne_zu_schreiben(tmp_path):
    store = st.Store(tmp_path)
    store.create(task([
        {"n": 1, "kind": "retrieve", "tool": "adc_brain_search", "status": "done", "outcome": "done"},
        {"n": 2, "kind": "approve", "status": "open"},
    ]))
    r = tr.run_step(store, FakeClient(), "t-1")
    assert r["reason"] == "hitl"
    assert r["state"] == "awaiting_approval"


def test_fehler_bricht_aufgabe_mit_grund_ab(tmp_path):
    store = st.Store(tmp_path)
    store.create(retrieve_then_draft())
    r = tr.run_step(store, FakeClient(fail="denied:class_exceeds_role"), "t-1")
    assert r["reason"] == "denied:class_exceeds_role"
    loaded = store.load("t-1")
    assert loaded.state == "aborted"
    assert "class_exceeds_role" in loaded.abort_reason
    assert loaded.steps[0].status == "open"


def test_lesen_ohne_pfad_ist_ein_fehler(tmp_path):
    store = st.Store(tmp_path)
    store.create(task([{"n": 1, "kind": "read", "status": "open"}]))
    with pytest.raises(ts.TaskError, match="Pfad"):
        tr.run_step(store, FakeClient(), "t-1")


def test_fertige_aufgabe_meldet_done(tmp_path):
    store = st.Store(tmp_path)
    t = task([
        {"n": 1, "kind": "retrieve", "status": "open"},
        {"n": 2, "kind": "draft", "status": "open"},
    ], task_id="t-2")
    store.create(t)
    t.complete_step(1, tool="adc_brain_search", hits=1)
    t.complete_step(2, artifact="art-1")
    store.save(t)
    r = tr.run_step(store, FakeClient(), "t-2")
    assert r["done"] and r["state"] == "done"


def test_endlosschleife_ist_ausgeschlossen(tmp_path):
    store = st.Store(tmp_path)
    steps = [{"n": i, "kind": "retrieve", "status": "open", "note": "q"} for i in range(1, 6)]
    store.create(task(steps))
    reports = tr.run_until_blocked(store, FakeClient(), "t-1", max_steps=2)
    assert len(reports) == 2
    assert store.load("t-1").steps[2].status == "open"


def test_ereignisse_halten_die_spur(tmp_path):
    store = st.Store(tmp_path)
    store.create(retrieve_then_draft())
    tr.run_until_blocked(store, FakeClient(), "t-1")
    kinds = [e["kind"] for e in store.events("t-1")]
    assert kinds == ["task_created", "step_done", "step_needs_model"]


FAKE_SERVER = r'''
import json, sys
for line in sys.stdin:
    msg = json.loads(line)
    mid = msg.get("id")
    if msg["method"] == "initialize":
        out = {"protocolVersion": "2026-07-28", "capabilities": {}, "serverInfo": {"name": "fake", "version": "1"}}
    elif msg["method"] == "tools/call":
        name = msg["params"]["name"]
        args = msg["params"]["arguments"]
        if name == "adc_brain_read" and args.get("path") == "boom":
            out = {"isError": True, "content": [{"type": "text", "text": "denied:not_indexed"}]}
        else:
            out = {"isError": False, "content": [{"type": "text", "text": "Inhalt"}]}
    else:
        sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "x"}}) + "\n")
        sys.stdout.flush()
        continue
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": mid, "result": out}) + "\n")
    sys.stdout.flush()
'''


def test_mcp_client_spricht_json_rpc(tmp_path):
    script = tmp_path / "fake.py"
    script.write_text(FAKE_SERVER)
    client = tr.McpClient([sys.executable, str(script)])
    try:
        assert client.call("adc_brain_search", {"query": "q"}) == "Inhalt"
        with pytest.raises(tr.McpError, match="not_indexed"):
            client.call("adc_brain_read", {"path": "boom"})
    finally:
        client.close()


def test_fehlender_server_ist_ein_klarer_fehler(tmp_path):
    with pytest.raises(tr.McpError, match="mcp_server_missing"):
        tr.default_client(tmp_path)
