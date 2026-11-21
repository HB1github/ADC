#!/usr/bin/env python3
"""Synthetischer Objekterkennungs-Datensatz "sensible Bereiche in Dokumentbildern" (YOLO-Format), nur Standardbibliothek + chromium.

Erkennt 7 Objektklassen: foto, kartennummer, iban, unterschrift, zugangsdaten, qr_code, stempel (Verwendung: spaeter Bereiche schwaerzen,
bevor ein Bild irgendwohin geht). Basis sind neutrale Seiten aus den v2-Vorlagen (Notiz, Folie, Rechnung, Vertrag, Lohn ohne eigene Zielobjekte) plus
zufaellig platzierte Zielobjekte. Rahmen kommen exakt aus dem Browser-Layout (getBoundingClientRect nach allen Transformationen); Verdeckungen, die ein
Zielobjekt ueberlagern, werden entfernt; Rahmen, die zu <60 % sichtbar sind oder <8 px messen, entfallen. Ca. 12 % der Bilder ohne Zielobjekt (Negative).
Alle Inhalte erfunden. Struktur (YOLO): OUT/images/{train,val,test}/*.png, OUT/labels/{train,val,test}/*.txt, OUT/data.yaml, manifest.csv, DATASET_CARD.md

Aufruf: python3 make_detection_dataset.py --out ~/adc-vision-det-v1 --train 2000 --val 400 --test 400 [--size 320] [--workers 6] [--seed 3] [--zip]
Layouts: Training = Layouts 0-2, Validierung = 3, Test = 4 (wie v2: Validierung/Test mit nie gesehenen Layouts).
"""
import argparse
import csv
import json
import random
import re
import shutil
import subprocess
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import make_dataset_v2 as v2
from make_dataset import MONO, name, num

NAMES = ["foto", "kartennummer", "iban", "unterschrift", "zugangsdaten", "qr_code", "stempel"]
# neutrale Basisseiten (Vorlage, Layout), die selbst keine Zielobjekte enthalten
BASES = {
    0: [("notiz", 0), ("folie", 0), ("rechnung", 0), ("lohn", 0)],
    1: [("notiz", 1), ("folie", 1), ("rechnung", 1), ("lohn", 1)],
    2: [("notiz", 2), ("folie", 2), ("rechnung", 2), ("vertrag", 2)],
    3: [("notiz", 3), ("folie", 3), ("lohn", 3)],
    4: [("notiz", 4), ("folie", 4), ("lohn", 4), ("vertrag", 4)],
}
BASE_FN = {"notiz": v2.notiz, "folie": v2.folie, "rechnung": v2.rechnung, "lohn": v2.lohn, "vertrag": v2.vertrag}
SPLIT_STYLES = {"train": (0, 1, 2), "val": (3,), "test": (4,)}

JS = """<script>window.addEventListener('load',function(){
var occ=[].slice.call(document.querySelectorAll('.occ')), els=[].slice.call(document.querySelectorAll('[data-box]'));
var W=document.body.offsetWidth,H=document.body.offsetHeight;
function inter(a,b){var x=Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left)),y=Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));return x*y;}
occ.forEach(function(o){var ro=o.getBoundingClientRect();for(var i=0;i<els.length;i++){var re=els[i].getBoundingClientRect();if(inter(ro,re)>0.1*Math.max(1,re.width*re.height)){o.remove();break;}}});
if(location.hash==='#boxes'){var out=[];els.forEach(function(e){var r=e.getBoundingClientRect();var a=Math.max(1,r.width*r.height);
var x0=Math.max(0,r.left),y0=Math.max(0,r.top),x1=Math.min(W,r.right),y1=Math.min(H,r.bottom);var vis=Math.max(0,x1-x0)*Math.max(0,y1-y0)/a;
out.push({c:e.getAttribute('data-box'),x0:x0,y0:y0,x1:x1,y1:y1,vis:vis});});
var p=document.createElement('pre');p.id='__boxes';p.textContent=JSON.stringify(out);document.body.appendChild(p);}});</script>"""


def widget(r, kind):
    mono = r.choice(MONO)
    if kind == "foto":
        return v2.photo(r).replace("<div ", "<div data-box='foto' ", 1)
    if kind == "kartennummer":
        return f"<div data-box='kartennummer' style='font-family:{mono};font-size:13px;letter-spacing:1.5px;background:#fffbe6;padding:2px 6px;border:1px solid #bbb;display:inline-block'>{num(r, 4)} {num(r, 4)} {num(r, 4)} {num(r, 4)}</div>"
    if kind == "iban":
        return f"<div data-box='iban' style='font-size:11px;display:inline-block;white-space:nowrap'>IBAN DE{num(r, 2)} {num(r, 4)} {num(r, 4)} {num(r, 4)} {num(r, 4)} {num(r, 2)}</div>"
    if kind == "unterschrift":
        return f"<div data-box='unterschrift' style='display:inline-block;border-bottom:1px solid #000;font-family:cursive;font-size:22px;padding:0 10px;transform:rotate({r.randint(-6, 6)}deg)'>{name(r).split()[0]} {name(r).split()[1][0]}.</div>"
    if kind == "zugangsdaten":
        key = r.choice(["API_KEY", "TOKEN", "DB_PASSWORD", "SECRET"])
        val = num(r, 6) + "".join(r.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(8))
        return f"<div data-box='zugangsdaten' style='font-family:{mono};font-size:11px;background:#1e1e2e;color:#7fff7f;padding:3px 6px;display:inline-block;white-space:nowrap'>{key}={val}</div>"
    if kind == "qr_code":
        cells = "".join(f"<div style='width:6px;height:6px;background:{r.choice(['#000', '#fff'])}'></div>" for _ in range(100))
        return f"<div data-box='qr_code' style='display:grid;grid-template-columns:repeat(10,6px);border:3px solid #fff;outline:1px solid #000;width:60px'>{cells}</div>"
    return f"<div data-box='stempel' style='width:54px;height:54px;border:3px double #b22;border-radius:50%;color:#b22;font-size:8px;text-align:center;padding-top:20px;box-sizing:border-box;transform:rotate({r.randint(-25, 25)}deg);font-weight:bold'>GEPRUEFT<br>{num(r, 3)}</div>"


def widgets(r, size):
    """0-4 Zielobjekte in getrennten Feldern (2 Spalten x 3 Zeilen) auf der Papierflaeche; ca. 12 % Negative."""
    if r.random() < 0.12:
        return ""
    paper = size * 0.88
    cw, ch = paper / 2, paper / 3
    slots = [(c, rw) for c in range(2) for rw in range(3)]
    r.shuffle(slots)
    out = ""
    for (c, rw) in slots[: r.randint(1, 4)]:
        kind = r.choice(NAMES)
        x = c * cw + r.uniform(4, 16)
        y = rw * ch + r.uniform(4, ch * 0.45)
        out += f"<div style='position:absolute;left:{x:.0f}px;top:{y:.0f}px;z-index:5'>{widget(r, kind)}</div>"
    return out


def page(split, i, seed, size, level):
    r = random.Random(seed)
    style = SPLIT_STYLES[split][i % len(SPLIT_STYLES[split])]
    kind, st = r.choice(BASES[style])
    body = BASE_FN[kind](r, st) + widgets(r, size)
    return v2.environment(r, size, body, level, script=JS), (kind, st)


def run(browser, args, timeout=60):
    with tempfile.TemporaryDirectory() as prof:
        return subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
                               "--disable-background-networking", "--disable-component-update", "--disable-sync", "--disable-extensions", f"--user-data-dir={prof}", *args],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout, check=False, text=True)


def render(task):
    html, png, lab, size, browser = task
    dom = run(browser, [f"--window-size={size},{size}", "--virtual-time-budget=1500", "--dump-dom", f"file://{html}#boxes"]).stdout
    m = re.search(r'<pre id="__boxes">(.*?)</pre>', dom, re.S)
    if not m:
        return False
    boxes = json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&"))
    run(browser, [f"--window-size={size},{size}", f"--screenshot={png}", f"file://{html}"])
    if not (png.exists() and png.stat().st_size > 500):
        return False
    lines = []
    for b in boxes:
        w, h = b["x1"] - b["x0"], b["y1"] - b["y0"]
        if b["vis"] < 0.6 or w < 8 or h < 8:
            continue
        lines.append(f"{NAMES.index(b['c'])} {(b['x0'] + w / 2) / size:.6f} {(b['y0'] + h / 2) / size:.6f} {w / size:.6f} {h / size:.6f}")
    lab.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return True


CARD = """# Datensatz-Karte: Objekterkennung "sensible Bereiche" (synthetisch, YOLO-Format)

- Zweck: Erkennung von {n} Objektklassen in Dokumentbildern ({names}); Grundlage fuer spaeteres Schwaerzen sensibler Bereiche vor der Weitergabe von Bildern.
- Rahmen exakt aus dem Browser-Layout; verdeckte/abgeschnittene Objekte (<60 % sichtbar) und Mini-Objekte (<8 px) ohne Rahmen; Verdeckungen ueber Zielobjekten entfernt; ca. 12 % Bilder ohne Zielobjekt.
- Layouts: Training = 0-2, Validierung = 3, Test = 4 (nie gesehene Layouts). Anzahl: train {tr}, val {va}, test {te}. Seed {seed}.
- Herkunft: vollstaendig synthetisch (`tools/vision_dataset/make_detection_dataset.py`), alle Inhalte erfunden.
- Grenzen: kuenstliche Seiten, Zielobjekte als Einblendungen; echte Scans/Fotos unterscheiden sich. Nie als alleinige Sicherung.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--train", type=int, default=2000)
    ap.add_argument("--val", type=int, default=400)
    ap.add_argument("--test", type=int, default=400)
    ap.add_argument("--size", type=int, default=320)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--browser", default=shutil.which("chromium") or "chromium")
    a = ap.parse_args()
    out = Path(a.out).expanduser()
    tmp = Path(tempfile.mkdtemp())
    counts = {"train": a.train, "val": a.val, "test": a.test}
    levels = {"train": 0.3, "val": 0.6, "test": 0.85}
    tasks, rows = [], []
    for split, n in counts.items():
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)
        for i in range(n):
            seed = a.seed * 9_000_011 + {"train": 0, "val": 400_000, "test": 800_000}[split] + i
            lvl = min(1.0, levels[split] * random.Random(seed).uniform(0.5, 1.15))
            html_text, base = page(split, i, seed, a.size, lvl)
            h = tmp / f"{split}_{i}.html"
            h.write_text(html_text, encoding="utf-8")
            stem = f"det_{split}_{i:05d}"
            tasks.append((h, out / "images" / split / f"{stem}.png", out / "labels" / split / f"{stem}.txt", a.size, a.browser))
            rows.append((split, stem, f"{base[0]}:{base[1]}", seed))
    with ThreadPoolExecutor(a.workers) as ex:
        ok = list(ex.map(render, tasks))
    shutil.rmtree(tmp, ignore_errors=True)
    for (h, png, lab, *_), o in zip(tasks, ok, strict=True):
        if not o:
            png.unlink(missing_ok=True)
            lab.unlink(missing_ok=True)
    with open(out / "manifest.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["split", "bild", "basis", "seed"])
        w.writerows(r for r, o in zip(rows, ok, strict=True) if o)
    (out / "data.yaml").write_text("path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnc: %d\nnames: [%s]\n" % (len(NAMES), ", ".join(NAMES)), encoding="utf-8")
    (out / "DATASET_CARD.md").write_text(CARD.format(n=len(NAMES), names=", ".join(NAMES), tr=a.train, va=a.val, te=a.test, seed=a.seed), encoding="utf-8")
    stats = {}
    for lab in (out / "labels").rglob("*.txt"):
        for ln in lab.read_text().splitlines():
            stats[NAMES[int(ln.split()[0])]] = stats.get(NAMES[int(ln.split()[0])], 0) + 1
    print(f"fertig: {sum(ok)}/{len(ok)} Bilder, Fehler: {len(ok) - sum(ok)}; Objekte je Klasse: {stats}")
    if a.zip:
        z = out.with_suffix(".zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
            for p in sorted(out.rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(out))
        print("zip:", z, f"{z.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
