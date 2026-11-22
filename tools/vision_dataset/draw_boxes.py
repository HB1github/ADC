#!/usr/bin/env python3
"""Sichtkontrolle fuer YOLO-Objekterkennungs-Datensaetze: zeichnet Rahmen+Klassennamen ueber Bilder (nur Standardbibliothek + chromium).
Aufruf: python3 draw_boxes.py DATENSATZ SPLIT AUSGABE.png [--n 6] [--cell 320] [--start 0]"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("root"); ap.add_argument("split"); ap.add_argument("out")
ap.add_argument("--n", type=int, default=6); ap.add_argument("--cell", type=int, default=320); ap.add_argument("--start", type=int, default=0)
a = ap.parse_args()
root = Path(a.root).expanduser()
names = []
for ln in (root / "data.yaml").read_text().splitlines():
    if ln.startswith("names:"):
        names = [x.strip() for x in ln.split("[", 1)[1].rstrip("]").split(",")]
col = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#008080", "#f032e6", "#bcf60c", "#9a6324", "#800000", "#000075", "#808000"]
imgs = sorted((root / "images" / a.split).glob("*.png"))[a.start:a.start + a.n]
cells = ""
for p in imgs:
    d = ""
    for ln in (root / "labels" / a.split / (p.stem + ".txt")).read_text().splitlines():
        if not ln.strip():
            continue
        c, x, y, w, h = ln.split()
        c = int(c); x, y, w, h = (float(v) * a.cell for v in (x, y, w, h))
        d += f"<div style='position:absolute;left:{x - w / 2:.0f}px;top:{y - h / 2:.0f}px;width:{w:.0f}px;height:{h:.0f}px;border:2px solid {col[c % 12]};box-sizing:border-box'><span style='background:{col[c % 12]};color:#fff;font:9px sans-serif;position:absolute;top:-11px;left:-2px;padding:0 2px;white-space:nowrap'>{names[c]}</span></div>"
    cells += f"<div style='position:relative;width:{a.cell}px;height:{a.cell}px;display:inline-block;margin:2px'><img src='file://{p}' width={a.cell} height={a.cell}>{d}</div>"
h = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False)
per_row = 3
h.write(f"<html><body style='margin:0;background:#888;width:{per_row * (a.cell + 4)}px'>{cells}</body></html>"); h.close()
rows = (len(imgs) + per_row - 1) // per_row
with tempfile.TemporaryDirectory() as prof:
    subprocess.run([shutil.which("chromium") or "chromium", "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--user-data-dir={prof}", f"--window-size={per_row * (a.cell + 4)},{rows * (a.cell + 4)}", f"--screenshot={a.out}", f"file://{h.name}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False, timeout=90)
print(a.out)
