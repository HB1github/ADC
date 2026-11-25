import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import speech_preprocess as sp
import speech_redact as sr

# -- Vorverarbeitung ------------------------------------------------------

def test_fuelllaute_verschwinden():
    assert sp.prepare("äh ich brauche ähm die Rechnung") == "ich brauche die Rechnung"


def test_stottern_wird_zusammengezogen():
    assert sp.prepare("die die Freigabe fehlt") == "die Freigabe fehlt"


def test_zahlwort_wird_ziffer():
    assert sp.prepare("Prüfe zwei drei tausend Euro") == "Prüfe 23000 Euro"


def test_kompositum_zahl():
    assert sp.prepare("eintausendzweihundertfünfzig Stück") == "1250 Stück"


def test_einundzwanzig():
    assert sp.prepare("am einundzwanzigsten") == "am einundzwanzigsten"
    assert sp.prepare("einundzwanzig Rechnungen") == "21 Rechnungen"


def test_buchstabierter_name_wird_zusammengezogen():
    assert sp.prepare("Sende an N o r d die Rechnung") == "Sende an Nord die Rechnung"


def test_normaler_text_bleibt_unveraendert():
    s = "Die Nord GmbH hat 3000 Euro offen."
    assert sp.prepare(s) == s


# -- Ausgabe-Redaktion ----------------------------------------------------

def test_passwort_wird_entfernt():
    r = sr.redact("Das Passwort ist geheim123.")
    assert "geheim123" not in r.text
    assert r.blocked
    assert "secret_assignment" in r.findings


def test_api_key_zuweisung():
    r = sr.redact("token=abcd1234 bitte nicht teilen")
    assert "abcd1234" not in r.text
    assert r.blocked


def test_iban_wird_entfernt():
    r = sr.redact("IBAN DE89 3704 0044 0532 0130 00 bestätigt")
    assert "DE89" not in r.text
    assert "iban" in r.findings


def test_kontonummer_wird_entfernt():
    r = sr.redact("Konto 1234567890123456 ist belastet")
    assert "1234567890123456" not in r.text
    assert "account_number" in r.findings


def test_email_wird_entfernt():
    r = sr.redact("Antwort an max.mustermann@example.com senden")
    assert "max.mustermann" not in r.text
    assert "email" in r.findings


def test_normaler_satz_bleibt_vorlesbar():
    s = "Die Rechnung über 3000 Euro ist freigegeben."
    r = sr.redact(s)
    assert r.text == s
    assert not r.blocked


def test_kurze_zahl_ist_kein_konto():
    r = sr.redact("Lieferung in 3 Tagen, Betrag 1250 Euro")
    assert not r.blocked


def test_speakable_liefert_nur_hinweis_bei_treffer():
    out = sr.speakable("Das Passwort ist geheim123.")
    assert "geheim123" not in out
    assert "nicht vorlesen" in out


def test_speakable_gibt_sauberen_text_durch():
    assert sr.speakable("Alles erledigt.") == "Alles erledigt."
