#!/usr/bin/env python3
"""Kontaktbogen (PNG) zur Sichtkontrolle eines Klassifizierungs-Datensatzes: je Klasse n Bilder eines Splits (nur Standardbibliothek + chromium).
Aufruf: python3 contact_sheet.py DATENSATZ SPLIT AUSGABE.png [--per 3] [--cell 160]"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("root"); ap.add_argument("split"); ap.add_argument("out")
ap.add_argument("--per", type=int, default=3); ap.add_argument("--cell", type=int, default=160)
a = ap.parse_args()
root = Path(a.root).expanduser() / a.split
rows = ""
for cls in sorted(p.name for p in root.iterdir() if p.is_dir()):
    imgs = sorted((root / cls).glob("*.png"))
    step = max(1, len(imgs) // a.per)
    pick = imgs[::step][: a.per]
    rows += f"<div style='display:flex;align-items:center;margin:1px 0'><div style='width:150px;font:11px sans-serif;color:#fff'>{cls}</div>" + "".join(f"<img src='file://{p}' width={a.cell} height={a.cell} style='margin:0 1px'>" for p in pick) + "</div>"
h = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False)
h.write(f"<html><body style='margin:4px;background:#555'>{rows}</body></html>"); h.close()
n = len([1 for p in root.iterdir() if p.is_dir()])
w, ht = 150 + a.per * (a.cell + 2) + 20, n * (a.cell + 3) + 12
with tempfile.TemporaryDirectory() as prof:
    subprocess.run([shutil.which("chromium") or "chromium", "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", f"--user-data-dir={prof}", f"--window-size={w},{ht}", f"--screenshot={a.out}", f"file://{h.name}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False, timeout=90)
print(a.out)
