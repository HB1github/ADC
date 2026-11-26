"""Pruefwerkzeug fuer coarse-to-fine: Parser und Fallformat, ohne Modellaufruf."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import ncm_probe as probe


def test_prompts_kommen_aus_dem_klassifizierer():
    system, sensitive = probe.prompts()
    assert system.startswith("Klassifiziere den Text")
    assert all(f"{c}:" in system for c in probe.CLASSES)
    assert sensitive.startswith("Pruefe, ob der Text vertrauliche")


def test_klasse_aus_json_und_aus_nacktem_wort():
    assert probe.parse_class('{"class": "Internal"}') == "Internal"
    assert probe.parse_class('```json\n{"class": "Restricted"}\n```') == "Restricted"
    assert probe.parse_class(" Confidential") == "Confidential"
    assert probe.parse_class("**public**") == "Public"


def test_unbekannt_ist_unsicher_statt_geraten():
    assert probe.parse_class("Unknown") is None
    assert probe.parse_class("") is None
    assert probe.parse_class("keine Ahnung") is None


def test_faelle_werden_mit_paar_gelesen(tmp_path):
    p = tmp_path / "x.md"
    p.write_text("# Strittige Faelle (2)\n\n## h14-001: Internal vs Confidential\n\n```\nAngebot Nr. 1\n```\n\n"
                 "## h14-002: Public vs Internal\n\n```\nNotiz\n```\n", encoding="utf-8")
    cases = probe.load_cases(p)
    assert [(c.case_id, c.a, c.b, c.text) for c in cases] == [
        ("h14-001", "Internal", "Confidential", "Angebot Nr. 1"),
        ("h14-002", "Public", "Internal", "Notiz"),
    ]
