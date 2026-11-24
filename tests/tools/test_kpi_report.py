"""Kennzahlen aus der Audit-Kette (tools/kpi_report.py) auf einer synthetischen Kette."""
import importlib.util
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load():
    spec = importlib.util.spec_from_file_location("kpi_report", ROOT / "tools" / "kpi_report.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_db(path, rows):
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE audit (seq INTEGER PRIMARY KEY, ts INTEGER NOT NULL, alg TEXT NOT NULL,"
        " event_type TEXT NOT NULL, actor TEXT NOT NULL, payload TEXT NOT NULL,"
        " prev_hash TEXT NOT NULL, hash TEXT NOT NULL, sig TEXT NOT NULL)")
    for i, (ts, ev, payload) in enumerate(rows, 1):
        conn.execute("INSERT INTO audit VALUES (?,?,?,?,?,?,'','','')",
                     (i, ts, "ed25519", ev, "agent:test", json.dumps(payload)))
    conn.commit()
    conn.close()


def test_metrics_from_chain(tmp_path):
    m = load()
    db = tmp_path / "audit.db"
    make_db(db, [
        (1000, "run_start", {"run_id": "r1"}),
        (1500, "model_call", {"ok": True, "model": "gemma4:e4b"}),
        (2000, "classify_decision", {"class": "Internal"}),
        (2500, "classify_decision", {"class": "Secret"}),
        (3000, "hitl_request", {"issue_id": "i1"}),
        (3500, "hitl_approved", {"issue_id": "i1"}),
        (4000, "hitl_rejected", {"issue_id": "i2"}),
        (4100, "broker_call", {"decision": "allow"}),
        (4200, "broker_call", {"decision": "deny", "reason": "class_exceeds_role"}),
        (4300, "brain_search", {"hits": 0}),
        (4400, "brain_search", {"hits": 2}),
        (5000, "run_end", {"run_id": "r1", "secs": 4.0}),
        (6000, "run_start", {"run_id": "r2"}),
        (6500, "run_failed", {"run_id": "r2", "secs": 0.5}),
    ])
    r = m.collect(db)
    assert r["entries"] == 14
    assert r["runs_started"] == 2
    assert r["runs_completed"] == 1
    assert r["runs_failed"] == 1
    assert r["runs_skipped"] == 0
    assert r["run_duration_p50_sec"] == 2.2
    assert r["model_calls"] == 1
    assert r["class_distribution"] == {"Internal": 1, "Secret": 1}
    assert r["hitl_requests"] == 1
    assert r["hitl_approved"] == 50.0
    assert r["hitl_rejected"] == 50.0
    assert r["broker_denied_rate"] == 50.0
    assert r["broker_denied_reasons"] == {"class_exceeds_role": 1}
    assert r["brain_searches"] == 2
    assert r["brain_searches_without_hits_rate"] == 50.0
    assert "akzeptanzrate" in r["not_from_audit"]


def test_since_filters_and_empty_db(tmp_path):
    m = load()
    db = tmp_path / "audit.db"
    make_db(db, [(1000, "run_start", {}), (10_000, "run_start", {})])
    assert m.collect(db, since=5000)["runs_started"] == 1
    assert m.collect(db)["run_duration_p50_sec"] is None
    assert m.collect(db)["hitl_approved"] is None


def test_skipped_runs_do_not_distort_duration(tmp_path):
    m = load()
    db = tmp_path / "audit.db"
    make_db(db, [
        (1_000, "run_start", {"run_id": "a"}),
        (1_100, "run_end", {"run_id": "a", "secs": 0.0, "skipped": "no_inputs"}),
        (2_000, "run_start", {"run_id": "b"}),
        (6_000, "run_end", {"run_id": "b", "secs": 4.0}),
    ])
    r = m.collect(db)
    assert r["runs_skipped"] == 1
    assert r["run_duration_p50_sec"] == 4.0


def test_round_trip_without_duration_uses_timestamps(tmp_path):
    m = load()
    db = tmp_path / "audit.db"
    make_db(db, [(1_000, "run_start", {"run_id": "r"}), (4_000, "run_end", {"run_id": "r"})])
    assert m.collect(db)["run_duration_p50_sec"] == 3.0


def test_unreadable_db_raises(tmp_path):
    m = load()
    try:
        m.collect(tmp_path / "missing.db")
    except m.KpiError as e:
        assert "db_unreadable" in str(e) or "schema_unreadable" in str(e)
    else:
        raise AssertionError("KpiError erwartet")
