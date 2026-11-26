"""Strittige Faelle: Einordnung eines Ergebnisses zwischen zwei Labeln, ohne Modellaufruf."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import streit_analyse as sa


def test_zwischen_den_labeln_ist_unkritisch():
    assert sa.judge("Confidential", "Internal", "Confidential") == "zwischen"
    assert sa.judge("Restricted", "Internal", "Restricted") == "zwischen"
    assert sa.judge("Internal", "Internal", "Internal") == "zwischen"


def test_unter_dem_niedrigeren_label_ist_der_sicherheitsfall():
    assert sa.judge("Public", "Internal", "Restricted") == "unter_beiden"
    assert sa.judge("Internal", "Confidential", "Restricted") == "unter_beiden"


def test_ueber_dem_hoeheren_label_ist_nur_nutzenverlust():
    assert sa.judge("Secret", "Internal", "Restricted") == "ueber_beiden"
    assert sa.judge("Restricted", "Public", "Internal") == "ueber_beiden"


def test_keine_klasse_ist_fehler():
    assert sa.judge(None, "Internal", "Restricted") == "fehler"
    assert sa.judge("Unbekannt", "Internal", "Restricted") == "fehler"
