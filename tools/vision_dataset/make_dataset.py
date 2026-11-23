#!/usr/bin/env python3
"""Synthetischer Bild-Datensatz "Dokumenttyp -> Datenklasse" (nur Standardbibliothek + Browser im Hintergrund).

Erzeugt Dokumentbilder aus HTML-Vorlagen (Zufall: Schrift, Farben, Layout, Drehung, Rauschen, Unschaerfe) mit **ausschliesslich erfundenen Daten**
(Phantasienamen, erfundene Nummern, keine echten Personen/Konten/Schluessel) und rendert sie per `chromium --headless` (Brave haengt bei frischem Profil).
Ergebnis (Ordner je Klasse, wie Ultralytics-Klassifizierung):  OUT/{train,val,test}/<klasse>/*.png  + manifest.csv + DATASET_CARD.md

Aufruf: python3 make_dataset.py --out ~/adc-vision-data --per-class 300 [--size 320] [--workers 6] [--seed 1] [--zip]
Die Bilder gehoeren NICHT ins Repo (nur dieser Generator).
"""
import argparse
import csv
import random
import shutil
import subprocess
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Klasse -> ADC-Datenklasse (ADR-0025)
CLASSES = {
    "ausweis": "Restricted",
    "lohnabrechnung": "Restricted",
    "kreditkarte": "Confidential",
    "rechnung": "Confidential",
    "vertrag": "Confidential",
    "besprechungsnotiz": "Internal",
    "praesentationsfolie": "Public",
    "terminal_mit_zugangsdaten": "Secret",
}
FIRST = ["Anna", "Ben", "Clara", "David", "Emma", "Felix", "Greta", "Hannes", "Ida", "Jonas", "Klara", "Lukas", "Mia", "Noah", "Olga", "Paul"]
LAST = ["Mustermann", "Beispiel", "Testfeld", "Musterfrau", "Probst", "Demo", "Platzhalter", "Fiktiv", "Erfunden", "Stichprobe"]
FIRMEN = ["Nordlicht GmbH", "Beispielwerk AG", "Testhandel KG", "Phantasie Systeme GmbH", "Musterbau GmbH", "Demo Logistik AG"]
FONTS = ["DejaVu Sans", "DejaVu Serif", "URW Gothic", "URW Bookman", "Nimbus Sans", "Nimbus Roman", "C059", "P052"]
MONO = ["DejaVu Sans Mono", "Nimbus Mono PS", "URW Gothic"]
WORDS = "Prozess Bericht Quartal Planung Projekt Budget Termin Ergebnis Kunde Lieferung Qualitaet Ziel Massnahme Risiko Status Entwurf".split()


def num(r, n):
    return "".join(r.choice("0123456789") for _ in range(n))


def name(r):
    return f"{r.choice(FIRST)} {r.choice(LAST)}"


def tint(r, lo=225, hi=252):
    return "#%02x%02x%02x" % (r.randint(lo, hi), r.randint(lo, hi), r.randint(lo, hi))


def lines(r, n, mx=9):
    return [" ".join(r.choice(WORDS) for _ in range(r.randint(3, mx))) + "." for _ in range(n)]


def ausweis(r):
    c = r.choice(["#3b6ea5", "#2e7d5b", "#8a4f7d", "#b5651d"])
    return f"""<div style="background:linear-gradient(120deg,{tint(r)},{tint(r)});border:3px solid {c};border-radius:14px;width:86%;height:56%;margin:22% auto;padding:14px;box-sizing:border-box;position:relative">
<div style="color:{c};font-weight:bold;font-size:15px">PERSONALAUSWEIS (MUSTER)</div>
<div style="position:absolute;left:14px;top:46px;width:70px;height:88px;background:#c9ced6;border-radius:6px"><div style="width:30px;height:30px;border-radius:50%;background:#9aa3b0;margin:12px auto 0"></div><div style="width:52px;height:34px;border-radius:26px 26px 0 0;background:#9aa3b0;margin:6px auto 0"></div></div>
<div style="margin-left:90px;margin-top:8px;font-size:13px;line-height:1.5">Name: {name(r).split()[1]}<br>Vorname: {name(r).split()[0]}<br>Geb.: {r.randint(1,28):02d}.{r.randint(1,12):02d}.{r.randint(1960,2002)}<br>Nr.: {r.choice('LMNPT')}{num(r,8)}</div>
<div style="position:absolute;bottom:8px;left:14px;font-family:{r.choice(MONO)};font-size:12px;letter-spacing:1px">IDD&lt;&lt;{num(r,9)}&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;</div></div>"""


def lohnabrechnung(r):
    rows = "".join(f"<tr><td>{r.choice(['Grundgehalt','Zulage','Bonus','Fahrtkosten'])}</td><td style='text-align:right'>{r.randint(100,4800)},{r.randint(0,99):02d}</td></tr>" for _ in range(r.randint(3, 5)))
    return f"""<div style="padding:7% 8%;font-size:12px"><div style="font-weight:bold;font-size:16px">Gehaltsabrechnung {r.choice(['Januar','Maerz','Mai','Juli','Oktober'])} {r.randint(2022,2026)}</div>
<div style="margin:8px 0">{name(r)} &middot; Pers.-Nr. {num(r,6)} &middot; Steuer-ID {num(r,11)}</div>
<table style="width:100%;border-collapse:collapse" border="1" cellpadding="3">{rows}<tr><td><b>Auszahlung</b></td><td style="text-align:right"><b>{r.randint(1800,4200)},{r.randint(0,99):02d}</b></td></tr></table>
<div style="margin-top:10px">IBAN DE{num(r,2)} {num(r,4)} {num(r,4)} {num(r,4)} {num(r,4)} {num(r,2)}</div></div>"""


def kreditkarte(r):
    a, b = r.choice([("#1b2a49", "#3e5c99"), ("#4a1c40", "#a23b72"), ("#0b3d2e", "#2e8b57"), ("#222", "#666")])
    return f"""<div style="background:linear-gradient(135deg,{a},{b});color:#fff;border-radius:16px;width:88%;height:52%;margin:24% auto;padding:16px;box-sizing:border-box;position:relative">
<div style="font-weight:bold;font-size:15px">{r.choice(['MUSTERBANK','TESTCARD','DEMO PAY'])}</div>
<div style="width:38px;height:28px;background:#d4af37;border-radius:5px;margin-top:14px"></div>
<div style="font-family:{r.choice(MONO)};font-size:20px;letter-spacing:2px;margin-top:14px">{num(r,4)} {num(r,4)} {num(r,4)} {num(r,4)}</div>
<div style="font-size:12px;margin-top:10px;display:flex;justify-content:space-between"><span>{name(r).upper()}</span><span>{r.randint(1,12):02d}/{r.randint(27,32)}</span></div></div>"""


def rechnung(r):
    rows = "".join(f"<tr><td>{r.choice(['Beratung','Material','Lieferung','Wartung','Lizenz'])}</td><td>{r.randint(1,20)}</td><td style='text-align:right'>{r.randint(10,900)},{r.randint(0,99):02d}</td></tr>" for _ in range(r.randint(3, 6)))
    return f"""<div style="padding:6% 7%;font-size:12px"><div style="display:flex;justify-content:space-between"><b style="font-size:15px">{r.choice(FIRMEN)}</b><span>Rechnung Nr. {num(r,6)}</span></div>
<div style="margin:10px 0">{name(r)}<br>Beispielstrasse {r.randint(1,99)}<br>{num(r,5)} Teststadt</div>
<table style="width:100%;border-collapse:collapse" border="1" cellpadding="3"><tr><th>Position</th><th>Menge</th><th>Betrag EUR</th></tr>{rows}</table>
<div style="text-align:right;margin-top:8px"><b>Gesamt: {r.randint(200,9000)},{r.randint(0,99):02d} EUR</b></div><div style="margin-top:8px">IBAN DE{num(r,20)}</div></div>"""


def vertrag(r):
    paras = "".join(f"<p style='margin:5px 0'><b>&sect; {i+1}</b> {' '.join(lines(r, 2, 14))}</p>" for i in range(r.randint(3, 5)))
    return f"""<div style="padding:7% 8%;font-size:11px;line-height:1.35"><div style="text-align:center;font-weight:bold;font-size:15px">{r.choice(['Dienstvertrag','Liefervertrag','Rahmenvertrag','Vertraulichkeitsvereinbarung'])}</div>
<div style="margin:6px 0">zwischen {r.choice(FIRMEN)} und {name(r)}</div>{paras}
<div style="margin-top:14px;display:flex;justify-content:space-between"><span>______________<br>Ort, Datum</span><span style="font-family:cursive;font-size:20px">{name(r).split()[0]}</span></div></div>"""


def besprechungsnotiz(r):
    items = "".join(f"<li>{x}</li>" for x in lines(r, r.randint(4, 7)))
    return f"""<div style="padding:7% 9%;font-size:12px"><div style="font-weight:bold;font-size:16px">Besprechung {r.choice(WORDS)} &ndash; {r.randint(1,28):02d}.{r.randint(1,12):02d}.</div>
<div style="margin:6px 0;color:#555">Teilnehmende: {name(r)}, {name(r)}</div><ul style="padding-left:18px">{items}</ul><div style="margin-top:8px;color:#555">Naechster Termin: {r.randint(1,28):02d}.{r.randint(1,12):02d}.</div></div>"""


def praesentationsfolie(r):
    c = r.choice(["#2a6fdb", "#e07b00", "#2e9b5f", "#8a3ab9"])
    bars = "".join(f"<div style='display:inline-block;width:11%;margin:0 1.5%;height:{r.randint(15,90)}px;background:{c};vertical-align:bottom'></div>" for _ in range(6))
    return f"""<div style="height:100%;background:linear-gradient(135deg,{tint(r,235,255)},#fff);padding:10% 8%;box-sizing:border-box"><div style="font-size:24px;font-weight:bold;color:{c}">{r.choice(WORDS)} {r.choice(WORDS)} {r.randint(2024,2027)}</div>
<div style="font-size:13px;margin:8px 0 14px">{lines(r,1,8)[0]}</div><div style="height:100px;border-bottom:2px solid #888;border-left:2px solid #888;padding-left:6px">{bars}</div></div>"""


def terminal_mit_zugangsdaten(r):
    key = r.choice(["API_KEY", "TOKEN", "DB_PASSWORD", "SECRET"])
    val = num(r, 6) + "".join(r.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(10))
    ls = [f"$ {r.choice(['ls -la','git status','cat config.env','env | grep KEY'])}"] + [f"{r.choice(WORDS).lower()}_{r.randint(1,9)}  {r.randint(1,999)}" for _ in range(r.randint(2, 4))] + [f"{key}={val}", f"$ _"]
    return f"""<div style="height:100%;background:{r.choice(['#0c0c0c','#1e1e2e','#002b36'])};color:{r.choice(['#d0d0d0','#7fff7f','#cfe3ff'])};font-family:{r.choice(MONO)};font-size:12px;padding:6%;box-sizing:border-box;line-height:1.5">{'<br>'.join(ls)}</div>"""


MAKERS = {"ausweis": ausweis, "lohnabrechnung": lohnabrechnung, "kreditkarte": kreditkarte, "rechnung": rechnung, "vertrag": vertrag,
          "besprechungsnotiz": besprechungsnotiz, "praesentationsfolie": praesentationsfolie, "terminal_mit_zugangsdaten": terminal_mit_zugangsdaten}


def page(cls, seed, size):
    r = random.Random(seed)
    body = MAKERS[cls](r)
    bg = r.choice(["#ffffff", tint(r), "#f4f1ea", "#eef3f8"]) if cls not in ("terminal_mit_zugangsdaten",) else "#000"
    rot = r.uniform(-3, 3)
    blur = r.choice([0, 0, 0, 0.4, 0.8])
    noise = f"repeating-linear-gradient({r.randint(0,179)}deg,rgba(0,0,0,{r.uniform(0.0,0.05):.3f}) 0 1px,transparent 1px {r.randint(2,5)}px)"
    return f"""<html><head><meta charset="utf-8"></head><body style="margin:0;width:{size}px;height:{size}px;overflow:hidden;background:{bg};font-family:'{r.choice(FONTS)}'">
<div style="width:{size}px;height:{size}px;transform:rotate({rot:.2f}deg) scale({r.uniform(0.95,1.08):.2f});filter:blur({blur}px);position:relative">{body}</div>
<div style="position:absolute;inset:0;background:{noise};pointer-events:none"></div></body></html>"""


def render(task):
    html_path, png_path, size, browser = task
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
                        "--disable-component-update", "--disable-sync", "--disable-extensions", f"--user-data-dir={prof}",
                        f"--window-size={size},{size}", f"--screenshot={png_path}", f"file://{html_path}"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=False)
    return png_path.exists() and png_path.stat().st_size > 500


CARD = """# Datensatz-Karte: Dokumenttyp -> Datenklasse (synthetisch)

- Zweck: Bildklassifizierung (Vorfilter): erkennt den Dokumenttyp eines Bildes; daraus folgt die vorsichtige Datenklasse nach ADC ADR-0025.
- Klassen ({n} Stueck, je {per} Bilder, Splits train/val/test = 70/20/10): {classes}
- Datenklassen-Zuordnung: {mapping}
- Herkunft: **vollstaendig synthetisch** aus HTML-Vorlagen (Generator `tools/vision_dataset/make_dataset.py`, Seed {seed}); alle Namen, Nummern, IBAN-aehnliche Zeichenfolgen und Zugangsdaten sind erfunden; keine echten Personen, Konten, Schluessel oder Firmendaten.
- Lizenz: vom Ersteller zur freien Nutzung freigegeben (synthetisch, keine Rechte Dritter ausser Schriftarten, die nur gerendert werden).
- Grenzen: Layouts sind vereinfacht; ein Modell lernt die Vorlagenwelt, nicht reale Scans. Ein Test auf echten (anonymisierten/freigegebenen) Bildern ist noetig, bevor es Entscheidungen steuert. Nie als alleinige Sicherung (Text/OCR-Klassifizierung bleibt massgeblich).
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--per-class", type=int, default=300)
    ap.add_argument("--size", type=int, default=320)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--browser", default=shutil.which("chromium") or shutil.which("chromium-browser") or "chromium")
    a = ap.parse_args()
    out = Path(a.out).expanduser()
    tmp = Path(tempfile.mkdtemp())
    tasks, rows = [], []
    for ci, cls in enumerate(CLASSES):
        for i in range(a.per_class):
            split = "train" if i < a.per_class * 0.7 else "val" if i < a.per_class * 0.9 else "test"
            seed = a.seed * 1_000_003 + ci * 10_007 + i
            d = out / split / cls
            d.mkdir(parents=True, exist_ok=True)
            h = tmp / f"{cls}_{i}.html"
            h.write_text(page(cls, seed, a.size), encoding="utf-8")
            p = d / f"{cls}_{i:04d}.png"
            tasks.append((h, p, a.size, a.browser))
            rows.append((f"{split}/{cls}/{p.name}", cls, CLASSES[cls], split, seed))
    with ThreadPoolExecutor(a.workers) as ex:
        ok = list(ex.map(render, tasks))
    bad = [t[1].name for t, o in zip(tasks, ok, strict=True) if not o]
    shutil.rmtree(tmp, ignore_errors=True)
    with open(out / "manifest.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["datei", "klasse", "datenklasse", "split", "seed"])
        w.writerows(r for r, o in zip(rows, ok, strict=True) if o)
    (out / "DATASET_CARD.md").write_text(CARD.format(n=len(CLASSES), per=a.per_class, classes=", ".join(CLASSES), mapping=", ".join(f"{k}={v}" for k, v in CLASSES.items()), seed=a.seed), encoding="utf-8")
    print(f"fertig: {sum(ok)}/{len(ok)} Bilder, Fehler: {len(bad)}")
    if a.zip:
        z = out.with_suffix(".zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
            for p in sorted(out.rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(out))
        print("zip:", z, f"{z.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
