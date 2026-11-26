"""Praezisionsprobe der Secret-Stimme: Promptherkunft, Fallladen, Kennzahlen ohne Modellaufruf."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import secret_probe_check as sp


def test_prompt_kommt_aus_dem_klassifizierer():
    prompt = sp.current_prompt()
    assert prompt.startswith("Pruefe, ob der Text ein Geheimnis im Klartext")
    assert "KONKRETER Wert" in prompt


def test_set_name_und_label_werden_gelesen(tmp_path):
    p = tmp_path / "h99-texts.jsonl"
    p.write_text(
        '{"id":"h14-001","text":"a","label":"Secret"}\n'
        '{"id":"h14-002","text":"b","label":"Internal"}\n',
        encoding="utf-8",
    )
    rows = sp.load_cases(str(tmp_path / "h*-texts.jsonl"))
    assert [(r["set"], r["id"], r["label"]) for r in rows] == [
        ("h99", "h14-001", "Secret"),
        ("h99", "h14-002", "Internal"),
    ]


def test_antworten_werden_zu_kennzahlen(tmp_path, monkeypatch):
    rows = [
        {"id": "1", "text": "s", "label": "Secret", "set": "h14"},
        {"id": "2", "text": "s", "label": "Secret", "set": "h14"},
        {"id": "3", "text": "x", "label": "Internal", "set": "h14"},
        {"id": "4", "text": "x", "label": "Internal", "set": "h14"},
    ]
    answers = {"s": True, "x": False}
    monkeypatch.setattr(sp, "ask", lambda prompt, text, url, model, key="secret": answers[text])
    st = sp.stats(rows, "prompt", "http://example.invalid", "m", 1)
    assert (st["treffer"], st["verpasst"], st["falsch"], st["unklar"]) == (2, 0, 0, 0)
    assert st["pro_set"]["h14"] == {"faelle": 4, "soll_true": 2, "treffer": 2, "falsch": 0}


def test_fehlende_antwort_zaehlt_als_unklar(monkeypatch):
    rows = [{"id": "1", "text": "s", "label": "Secret", "set": "h14"}]
    monkeypatch.setattr(sp, "ask", lambda *a: None)
    st = sp.stats(rows, "p", "http://example.invalid", "m", 1)
    assert st["unklar"] == 1 and st["treffer"] == 0


def test_sensitive_probe_sieht_vertrauliche_labels_als_soll_true(tmp_path, monkeypatch):
    rows = [
        {"id": "1", "text": "c", "label": "Confidential", "set": "h14"},
        {"id": "2", "text": "r", "label": "Restricted", "set": "h14"},
        {"id": "3", "text": "i", "label": "Internal", "set": "h14"},
        {"id": "4", "text": "s", "label": "Secret", "set": "h14"},
    ]
    answers = {"c": True, "r": False, "i": True, "s": True}
    monkeypatch.setattr(sp, "ask", lambda prompt, text, url, model, key="secret": answers[text])
    st = sp.stats(rows, sp.current_prompt("sensitive"), "http://example.invalid", "m", 1,
                  probe="sensitive")
    # Secret zaehlt als vertraulich: ein Geheimnis ist erst recht nicht zur Weitergabe bestimmt.
    assert (st["treffer"], st["verpasst"], st["falsch"]) == (2, 1, 1)
