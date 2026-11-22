#!/usr/bin/env python3
"""Leitet aus einem Klassifizierungs-Datensatz einen Teil mit weniger Klassen ab (Kopie, gefiltertes Manifest, eigene Karte).
Aufruf: python3 derive_subset.py QUELLE ZIEL KLASSE[,KLASSE...] VERSIONSNAME [--zip]"""
import csv
import shutil
import sys
import zipfile
from pathlib import Path

src, dst, keep, ver = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser(), sys.argv[3].split(","), sys.argv[4]
for split in ("train", "val", "test"):
    for c in keep:
        shutil.copytree(src / split / c, dst / split / c, dirs_exist_ok=True)
rows = [r for r in csv.DictReader(open(src / "manifest.csv")) if r["klasse"] in keep]
with open(dst / "manifest.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
card = (src / "DATASET_CARD.md").read_text()
(dst / "DATASET_CARD.md").write_text(card.replace("v4", ver).replace("v3", ver) + f"\n(Teilmenge von {src.name}: Klassen {', '.join(keep)}.)\n")
print(len(rows), "Bilder in", dst)
if "--zip" in sys.argv:
    z = dst.with_suffix(".zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
        for p in sorted(dst.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(dst))
    print("zip:", z, f"{z.stat().st_size / 1e6:.1f} MB")
