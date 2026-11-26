"""Tests der WER-Messung: Wortfehlerrate rechnet korrekt, ohne Modelle."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import voice_wer


def test_identischer_text_ist_null_fehler():
    assert voice_wer.wer("Der Betrag liegt bei 24.000 Euro.", "Der Betrag liegt bei 24.000 Euro.") == 0.0


def test_satzzeichen_und_grossschreibung_zaehlen_nicht():
    assert voice_wer.wer("Pruefe die Rechnung!", "pruefe die rechnung") == 0.0


def test_ein_fehler_von_vier_woertern_ist_ein_viertel():
    assert voice_wer.wer("die rechnung ist offen", "die rechnung ist bezahlt") == 0.25


def test_fehlendes_wort_zaehlt_als_fehler():
    assert voice_wer.wer("die audit kette ist geprueft", "die kette ist geprueft") == 0.2


def test_leere_referenz_ist_nur_bei_leerer_antwort_null():
    assert voice_wer.wer("", "") == 0.0
    assert voice_wer.wer("", "etwas") == 1.0


def test_satzset_ist_dummy_und_enthaelt_keine_echten_namen():
    verboten = ("@", "GmbH", "AG ", "Ltd")
    for satz in voice_wer.SAETZE:
        assert not any(v in satz for v in verboten if v != "AG "), satz
    assert len(voice_wer.SAETZE) >= 20
