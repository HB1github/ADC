"""WER-Messung der lokalen Sprachkette auf einem festen Satzset (P1-Abnahme).

Der Ablauf ist bewusst ein Roundtrip: Piper spricht, faster-whisper hoert zu, der
Text wird gegen den gesprochenen verglichen. Das misst **die Kette**, nicht ein
Mikrofon - Raumhall und Mikrofonqualitaet kommen spaeter dazu und sind hier
ausdruecklich nicht abgedeckt.

Die Saetze sind Dummy-Daten mit Fachbegriffen, keine echten Kunden- oder
Personendaten. Ausgabe: WER gesamt, WER je Satz, die schlechtesten Faelle.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import voice
from speech_preprocess import normalise_numbers

SAETZE = [
    "Bitte pruefe die Rechnung von Nordwind Logistik mit dem Zahlungsziel dreissig Tage.",
    "Der Rechnungseingang wird jeden Morgen gesichtet und dann freigegeben.",
    "Diese Notiz ist die Datenklasse Confidential und darf nicht nach draussen.",
    "Die Audit Kette hat fuenfzehntausend Eintraege und ist unversehrt.",
    "Lege eine Aufgabe fuer die Rolle Einkauf an und hole die Freigabe ein.",
    "Wie viele offene Rechnungen gibt es im Monat Oktober?",
    "Der Lieferant Bergblick Systeme hat eine Reaktionszeit von vier Stunden zugesagt.",
    "Bitte fasse die letzten drei Entscheidungen zur Datenklasse Internal zusammen.",
    "Der Betrag liegt bei vierundzwanzigtausend Euro netto.",
    "Suche im Vault nach dem Prozess fuer den Rechnungseingang.",
    "Die Freigabe erfolgt mit Passkey und nicht per Sprache.",
    "Zeige mir die Rollen, die auf Confidential zugreifen duerfen.",
    "Der Rahmenvertrag mit Werra Sensorik laeuft noch sechs Monate.",
    "Erstelle aus dieser Sitzung eine Notiz ohne Betraege und ohne Personendaten.",
    "Wie lautet der naechste offene Schritt in dieser Aufgabe?",
    "Die Preise stehen in der veroeffentlichten Preisliste im Onlineshop.",
    "Bitte eskaliere an die Geschaeftsfuehrung, weil die Frist morgen endet.",
    "Der Sicherheitsvorfall betraf achtzehn Konten auf einem Dateiserver.",
    "Ich brauche eine kurze Antwort ohne Zahlen, nur die Einschaetzung.",
    "Pruefe bitte, ob die Quellen in der Antwort genannt sind.",
]


_UMLAUT = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def normalise(text: str) -> str:
    """Beide Seiten gleich behandeln, damit die Zahl keine Kunstfehler erzeugt.

    "fuenfzehntausend" und "15.000" sind derselbe Inhalt; ohne Normalisierung
    zaehlt die Umwandlung des Erkenners als Wortfehler und der WER wird unbrauchbar.
    """
    text = text.lower().translate(_UMLAUT)
    text = normalise_numbers(text)
    text = re.sub(r"(?<=\d)[.,](?=\d{3}\b)", "", text)  # Tausenderpunkte
    text = text.replace("-", "")  # Online-Shop = Onlineshop (deutsche Komposita)
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def words(text: str) -> list[str]:
    return normalise(text).split()


def wer(ref: str, hyp: str) -> float:
    r, h = words(ref), words(hyp)
    if not r:
        return 0.0 if not h else 1.0
    prev = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        cur = [i]
        for j, hw in enumerate(h, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (rw != hw)))
        prev = cur
    return prev[-1] / len(r)


def run(saetze: list[str], keep: Path | None = None) -> dict:
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, satz in enumerate(saetze, 1):
            wav = Path(tmp) / f"s{i:02d}.wav"
            voice.synthesize(satz, wav)
            t = voice.transcribe(wav)
            rows.append({"i": i, "soll": satz, "ist": t.text, "wer": round(wer(satz, t.text), 3),
                         "soll_norm": normalise(satz), "ist_norm": normalise(t.text)})
            if keep:
                keep.mkdir(parents=True, exist_ok=True)
                (keep / wav.name).write_bytes(wav.read_bytes())
    total = round(sum(r["wer"] for r in rows) / len(rows), 4)
    return {
        "saetze": len(rows),
        "wer": total,
        "wer_pct": round(100 * total, 1),
        "ziel_12_prozent_erreicht": total <= 0.12,
        "schlechteste": sorted(rows, key=lambda r: -r["wer"])[:5],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=None, help="JSON-Bericht schreiben")
    ap.add_argument("--keep", default=None, help="WAVs behalten (Verzeichnis)")
    a = ap.parse_args(argv)
    try:
        r = run(SAETZE, Path(a.keep) if a.keep else None)
    except voice.VoiceError as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(r, ensure_ascii=False, indent=1)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
