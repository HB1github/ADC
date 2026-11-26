"""Messlaeufe duerfen nie in die Produktionskette schreiben."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import holdout_pipeline
import stimme_regression
import streit_analyse


@pytest.mark.parametrize("db", [
    "run/audit.db",
    "./run/audit.db",
    "/home/deb/adc-wp1b/run/audit.db",
    "~/adc-wp1b/run/audit.db",
    "/home/deb/adc-wp1b/run/../run/audit.db",
])
@pytest.mark.parametrize("tool,extra", [
    (stimme_regression, ["--cases", "/nicht/da.json", "--old", "a", "--new", "b"]),
    (streit_analyse, ["--file", "/nicht/da.md", "--binary", "a"]),
])
def test_produktionsdatenbank_wird_abgelehnt(tool, extra, db):
    with pytest.raises(SystemExit) as e:
        tool.main(["x", *extra, "--db", db, "--key", "k"])
    assert "Produktionskette" in str(e.value)


@pytest.mark.parametrize("db", ["/home/deb/rsi/rsi.db", "eval/audit.db", "/tmp/x/audit.db"])
def test_eigene_messdatenbank_ist_erlaubt(db):
    from audit_guard import require_eval_db
    require_eval_db(db)


def test_holdout_messlauf_lehnt_die_produktionskette_ab(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "argv", ["x", "--cases", str(tmp_path / "keine.jsonl"), "--out", str(tmp_path / "o.json"),
                                      "--vm", "--db", "/home/deb/adc-wp1b/run/audit.db", "--key", "k"])
    with pytest.raises(SystemExit) as e:
        holdout_pipeline.main()
    assert "Produktionskette" in str(e.value)


def test_sprachprobe_nutzt_nicht_die_produktionskette():
    source = (ROOT / "tools" / "adc-classify-one.py").read_text()
    assert "/run/audit." not in source
    assert "/eval/audit.db" in source and "/eval/audit.key" in source

