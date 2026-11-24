"""Leitplanken des RSI-Loops (tools/rsi_loop.py), ohne Messlauf."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load():
    spec = importlib.util.spec_from_file_location("rsi_loop", ROOT / "tools" / "rsi_loop.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pins_cover_gate_and_generator():
    m = load()
    names = {p.name for p in m.PINNED}
    assert {"holdout14_gen.py", "holdout-seal.sh", "holdout_pipeline.py", "gate_classify.py"} <= names


def test_changed_pinned_file_stops_run(tmp_path, monkeypatch):
    m = load()
    target = tmp_path / "gate_classify.py"
    target.write_text("x\n")
    monkeypatch.setattr(m, "PINS", tmp_path / "pins.sha256")
    monkeypatch.setattr(m, "ROOT", tmp_path)
    monkeypatch.setattr(m, "PINNED", [target])
    m.pin()
    assert m.verify_pins(strict=False) is True
    target.write_text("manipuliert\n")
    assert m.verify_pins(strict=False) is False


def test_missing_pins_refuses():
    m = load()
    m.PINS = Path("/nonexistent/pins.sha256")
    try:
        m.verify_pins()
    except SystemExit as e:
        assert "Pins" in str(e)
    else:
        raise AssertionError("ohne Pins muss der Loop abbrechen")


def test_cluster_groups_by_direction_and_template():
    m = load()
    rows = [
        {"id": "a1", "label": "Internal", "pred": "Confidential"},
        {"id": "a2", "label": "Internal", "pred": "Confidential"},
        {"id": "b1", "label": "Public", "pred": "Internal"},
        {"id": "c1", "label": "Secret", "pred": "Secret"},
    ]
    cases = {
        "a1": {"text": "Entwurf 3. Mai: Kunde X fragt nach Angebot."},
        "a2": {"text": "Entwurf 7. Juni: Kunde Y fragt nach Angebot."},
        "b1": {"text": "Ankuendigung: Ferienkurs am 3. Mai."},
        "c1": {"text": "Passwort: geheim"},
    }
    groups = m.cluster(rows, cases)
    assert groups[0][0][:2] == ("Internal", "Confidential")
    assert len(groups[0][1]) == 2
    assert all(lab != "Secret" or pred != "Secret" for (lab, pred, _), _ in groups)


def test_new_set_is_added_to_gitignore(tmp_path, monkeypatch):
    m = load()
    (tmp_path / ".gitignore").write_text("x\n")
    monkeypatch.setattr(m, "ROOT", tmp_path)
    m.ignore_set("h19-texts.jsonl")
    lines = (tmp_path / ".gitignore").read_text().split()
    assert "h19-*.jsonl" in lines and "h19-*.md" in lines
