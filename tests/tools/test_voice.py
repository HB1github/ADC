"""Tests der Sprachschicht (P1) ohne Modelle: Chunking, Redaktion, fail-closed."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import voice


def test_leerer_text_ergibt_keine_stuecke():
    assert voice.chunks("") == []
    assert voice.chunks("   \n ") == []


def test_stuecke_bleiben_unter_der_grenze_und_verlieren_nichts():
    text = " ".join([f"Satz {i} mit etwas Inhalt." for i in range(80)])
    parts = voice.chunks(text, limit=200)
    assert all(len(p) <= 200 for p in parts), [len(p) for p in parts]
    assert " ".join(parts) == text


def test_schnitt_bevorzugt_satzende():
    text = "Erster Satz. Zweiter Satz. Dritter Satz."
    parts = voice.chunks(text, limit=30)
    assert parts[0] == "Erster Satz. Zweiter Satz."


def test_ohne_leerzeichen_wird_hart_geschnitten_und_nichts_verschluckt():
    text = "x" * 500
    parts = voice.chunks(text, limit=100)
    assert sum(len(p) for p in parts) == 500


def test_secret_wird_nicht_vorgelesen():
    s = voice.for_speech("Das Passwort ist Nebelkraehe-42! Bitte beachten.")
    assert s.blocked is True
    assert len(s.chunks) == 1
    assert "Nebelkraehe" not in " ".join(s.chunks)


def test_iban_und_mail_werden_nicht_vorgelesen():
    for text in (
        "Die IBAN lautet DE89 3704 0044 0532 0130 00 und ist hinterlegt.",
        "Bitte an max.mustermann@example.invalid schicken.",
    ):
        assert voice.for_speech(text).blocked is True


def test_harmlose_antwort_wird_vorgelesen():
    s = voice.for_speech("Die Audit-Kette ist geprueft. Alle Eintraege sind unversehrt.")
    assert s.blocked is False
    assert len(s.chunks) == 1
    assert "unversehrt" in s.chunks[0]


def test_kaputtes_wav_ist_ein_klarer_fehler(tmp_path):
    p = tmp_path / "kaputt.wav"
    p.write_bytes(b"AAAA")
    with pytest.raises(voice.VoiceError):
        voice.transcribe(p)


def test_fehlende_datei_ist_ein_klarer_fehler():
    with pytest.raises(voice.VoiceError, match="fehlt oder ist leer"):
        voice.transcribe("/tmp/gibt-es-nicht.wav")


def test_leere_datei_ist_ein_klarer_fehler(tmp_path):
    p = tmp_path / "leer.wav"
    p.write_bytes(b"")
    with pytest.raises(voice.VoiceError, match="fehlt oder ist leer"):
        voice.transcribe(p)


def test_zu_langes_audio_wird_abgelehnt(tmp_path, monkeypatch):
    import wave
    p = tmp_path / "lang.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * int(16000 * (voice.MAX_SECONDS + 5)))
    with pytest.raises(voice.VoiceError, match="laenger als"):
        voice.transcribe(p)


def test_cli_plan_zeigt_sperre_ohne_modell(capsys):
    rc = voice.main(["plan", "--text", "Das Passwort ist geheim123."])
    out = capsys.readouterr().out
    assert rc == 0
    assert '"blocked": true' in out
