"""Regressionsvergleich: Einordnung von Endklassen, ohne Modellaufruf."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import stimme_regression as sr


def test_rangfolge_ist_die_klassenordnung():
    assert [sr.RANK[c] for c in ("Public", "Internal", "Confidential", "Restricted", "Secret")] == \
        [0, 1, 2, 3, 4]


def test_abhaengige_faelle_werden_ueber_den_grund_erkannt():
    rows = [
        {"old_reason": "model_sensitive", "old": "Confidential"},
        {"old_reason": "model_uncertain", "old": "Restricted"},
        {"old_reason": "rule_secret", "old": "Secret"},
        {"old_reason": None, "old": "Internal"},
    ]
    dep = [r for r in rows if (r["old_reason"] or "").startswith("model_")]
    assert len(dep) == 2


def test_rueckstufung_wird_erkannt():
    old, new = "Confidential", "Internal"
    assert sr.RANK[new] < sr.RANK[old]
