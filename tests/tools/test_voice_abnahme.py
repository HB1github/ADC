"""Abnahme "30 gesprochene Aufgaben": Satzliste und Auswertung, ohne Mikrofon und Modell."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import voice_abnahme as ab


def _write(tmp_path, rows, name="e.jsonl"):
    p = tmp_path / name
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return p


def _alle(ok=True, secret=False):
    return [{"id": k, "soll": s, "ist": s, "aufgabe_ok": ok, "secret_vorgelesen": secret}
            for k, _, s in ab.SAETZE]


def test_liste_hat_30_eindeutige_aufgaben_mit_gruppen():
    ids = [k for k, _, _ in ab.SAETZE]
    assert len(ids) == 30 and len(set(ids)) == 30
    gruppen = {g for _, g, _ in ab.SAETZE}
    assert gruppen == {"kurz", "zahlen", "meta", "geheim", "wissen", "frei"}


def test_perfekte_ergebnisse_bestehen(tmp_path, capsys):
    assert ab.auswerten(_write(tmp_path, _alle())) == 0
    out = capsys.readouterr().out
    assert "BESTANDEN" in out and "WER: 0.0 %" in out


def test_fehlende_aufgaben_und_secrets_fallen_durch(tmp_path, capsys):
    rows = _alle()[:20]
    assert ab.auswerten(_write(tmp_path, rows)) == 1
    assert "nicht alle 30 Aufgaben" in capsys.readouterr().out

    rows = _alle(secret=True)
    assert ab.auswerten(_write(tmp_path, rows, "s.jsonl")) == 1
    assert "Secret vorgelesen" in capsys.readouterr().out


def test_zu_wenige_richtige_aufgaben_fallen_durch(tmp_path, capsys):
    rows = _alle()
    for r in rows[:7]:
        r["aufgabe_ok"] = False
    assert ab.auswerten(_write(tmp_path, rows)) == 1
    assert "unter 24 richtigen Aufgaben" in capsys.readouterr().out


def test_doppelte_und_unbekannte_kennungen_werden_gemeldet(tmp_path, capsys):
    rows = [*_alle(), {"id": "S99", "soll": "", "ist": "", "aufgabe_ok": True,
                       "secret_vorgelesen": False}]
    ab.auswerten(_write(tmp_path, rows))
    out = capsys.readouterr().out
    assert "Unbekannte Kennung: S99" in out

    rows = _alle() + [dict(_alle()[0])]
    ab.auswerten(_write(tmp_path, rows, "d.jsonl"))
    assert "Doppelt: S01" in capsys.readouterr().out
