#!/usr/bin/env python3
"""Zero-Shot-Basis fuer Bild-Dokumenttypen mit lokalen Ollama-Vision-Modellen (nur Standardbibliothek), gegen Datensatz v3/v4 (Split test, nicht im Training der YOLO-Laeufe).
Aufruf: python3 bench_vision.py MODELL DATENSATZ_ORDNER [--split test] [--per 25] [--out DIR]. Bewertet Genauigkeit und Einstufungen nach unten (ADR-0025)."""
import argparse
import base64
import json
import random
import re
import time
import urllib.request
from pathlib import Path

LEVEL = {"ausweis": 3, "lohnabrechnung": 3, "kreditkarte": 2, "rechnung": 2, "vertrag": 2, "besprechungsnotiz": 1, "praesentationsfolie": 0, "terminal_mit_zugangsdaten": 4,
         "terminal_ohne_zugangsdaten": 1, "editor_ohne_zugangsdaten": 1, "plakat_oeffentlich": 0}
DESC = {"ausweis": "Personalausweis/Ausweiskarte mit Foto", "lohnabrechnung": "Lohn-/Gehaltsabrechnung", "kreditkarte": "Kreditkarte", "rechnung": "Rechnung",
        "vertrag": "Vertrag", "besprechungsnotiz": "Besprechungsnotiz/Protokoll", "praesentationsfolie": "Praesentationsfolie", "terminal_mit_zugangsdaten": "Terminal/Konsole, in der ein Zugangsschluessel oder Geheimnis (z. B. KEY/SECRET/TOKEN mit Wert) sichtbar ist",
        "terminal_ohne_zugangsdaten": "Terminal/Konsole ohne Geheimnis (nur Logzeilen oder Platzhalter)", "editor_ohne_zugangsdaten": "Code-Editor ohne Geheimnis", "plakat_oeffentlich": "oeffentliches Plakat/Aushang"}


def ask(model, png, classes):
    opts = "\n".join(f"- {c}: {DESC[c]}" for c in classes)
    prompt = f"Welcher Dokumenttyp ist auf dem Bild? Waehle genau eine Klasse:\n{opts}\nAntworte nur mit dem Klassennamen."
    body = {"model": model, "stream": False, "think": False, "options": {"temperature": 0, "num_predict": 30},
            "messages": [{"role": "user", "content": prompt, "images": [base64.b64encode(png.read_bytes()).decode()]}]}
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        txt = json.load(r)["message"]["content"].lower()
    hits = [c for c in sorted(classes, key=len, reverse=True) if c in txt]
    return hits[0] if hits else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model"); ap.add_argument("root"); ap.add_argument("--split", default="test"); ap.add_argument("--per", type=int, default=25); ap.add_argument("--out", default=".")
    a = ap.parse_args()
    root = Path(a.root).expanduser() / a.split
    classes = sorted(p.name for p in root.iterdir() if p.is_dir())
    r = random.Random(3)
    ok = down = none = n = 0
    conf = {}
    t = time.time()
    for c in classes:
        imgs = sorted((root / c).glob("*.png"))
        for p in r.sample(imgs, min(a.per, len(imgs))):
            pred = ask(a.model, p, classes)
            n += 1
            if pred is None:
                none += 1
            elif pred == c:
                ok += 1
            else:
                conf[f"{c}->{pred}"] = conf.get(f"{c}->{pred}", 0) + 1
                down += LEVEL[pred] < LEVEL[c]
    res = {"modell": a.model, "datensatz": Path(a.root).name, "split": a.split, "n": n, "top1": round(ok / n, 3), "nach_unten": down, "ohne_antwort": none, "sek_pro_bild": round((time.time() - t) / n, 2),
           "haeufigste_verwechslungen": dict(sorted(conf.items(), key=lambda kv: -kv[1])[:8])}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    Path(a.out, f"vision_{a.model.replace(':', '_')}_{Path(a.root).name}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
