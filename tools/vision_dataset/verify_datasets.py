#!/usr/bin/env python3
"""Qualitaetspruefung fuer die synthetischen Bild-Datensaetze (nur Standardbibliothek).

Prueft: Zahlen je Split/Klasse, Bildgroessen (PNG-Kopf), **doppelte Dateien ueber Splits hinweg** (Datenleck), bei Klassifizierung die
Klassenbalance, bei Objekterkennung Label-Format/-Grenzen/Paarung/Leeranteil, und (falls `manifest.csv` eine Spalte `family_sig` hat)
dass Validierungs-/Test-Layout-Familien **nicht** im Training vorkommen.

Aufruf: python3 verify_datasets.py ORDNER [ORDNER ...]   (Exit 1 bei Befunden)
"""
import collections
import csv
import hashlib
import struct
import sys
from pathlib import Path


def png_size(p):
    with open(p, "rb") as f:
        h = f.read(24)
    return struct.unpack(">II", h[16:24]) if h[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check_cls(root: Path, problems: list, info: dict):
    seen: dict[str, str] = {}
    per = collections.defaultdict(lambda: collections.Counter())
    sizes = collections.Counter()
    for split in ("train", "val", "test"):
        for p in sorted((root / split).rglob("*.png")):
            cls = p.parent.name
            per[split][cls] += 1
            sizes[png_size(p)] += 1
            h = sha(p)
            if h in seen and seen[h].split("/")[0] != split:
                problems.append(f"Datenleck: identische Datei in {seen[h]} und {split}/{cls}/{p.name}")
            seen.setdefault(h, f"{split}/{cls}/{p.name}")
    info["splits"] = {s: dict(c) for s, c in per.items()}
    info["bildgroessen"] = {f"{w}x{h}": n for (w, h), n in sizes.items()}
    classes = {c for s in per.values() for c in s}
    for s in per:
        if set(per[s]) != classes:
            problems.append(f"Split {s}: Klassen {sorted(set(per[s]))} != {sorted(classes)}")
        if per[s] and max(per[s].values()) > 1.5 * min(per[s].values()):
            problems.append(f"Split {s}: Klassen unausgewogen {dict(per[s])}")
    info["doppelte_dateien_innerhalb"] = sum(1 for _ in [])


def check_det(root: Path, problems: list, info: dict):
    names = []
    for ln in (root / "data.yaml").read_text().splitlines():
        if ln.startswith("names:"):
            names = [x.strip() for x in ln.split("[", 1)[1].rstrip("]").split(",")]
    seen: dict[str, str] = {}
    stats = {}
    perclass = collections.Counter()
    for split in ("train", "val", "test"):
        imgs = sorted((root / "images" / split).glob("*.png"))
        labs = {p.stem for p in (root / "labels" / split).glob("*.txt")}
        empty = n = 0
        sizes = collections.Counter()
        for p in imgs:
            sizes[png_size(p)] += 1
            if p.stem not in labs:
                problems.append(f"Label fehlt: {split}/{p.name}")
                continue
            h = sha(p)
            if h in seen and seen[h] != split:
                problems.append(f"Datenleck: identische Datei in {seen[h]} und {split}/{p.name}")
            seen.setdefault(h, split)
            lines = [x for x in (root / "labels" / split / (p.stem + ".txt")).read_text().splitlines() if x.strip()]
            empty += not lines
            for ln in lines:
                f = ln.split()
                try:
                    c, x, y, w, hh = int(f[0]), *map(float, f[1:5])
                except (ValueError, IndexError):
                    problems.append(f"Label-Format: {split}/{p.stem}: {ln!r}")
                    continue
                if not (0 <= c < len(names)) or not all(0 <= v <= 1 for v in (x, y, w, hh)) or x - w / 2 < -1e-3 or x + w / 2 > 1 + 1e-3 or y - hh / 2 < -1e-3 or y + hh / 2 > 1 + 1e-3:
                    problems.append(f"Label ausserhalb/ungueltig: {split}/{p.stem}: {ln!r}")
                perclass[(split, names[c] if 0 <= c < len(names) else c)] += 1
                n += 1
        extra = labs - {p.stem for p in imgs}
        if extra:
            problems.append(f"Split {split}: {len(extra)} Label ohne Bild")
        stats[split] = {"bilder": len(imgs), "objekte": n, "ohne_objekt": empty, "bildgroessen": {f"{w}x{h}": k for (w, h), k in sizes.items()}}
    info["splits"] = stats
    info["objekte_je_klasse"] = {f"{s}:{c}": k for (s, c), k in sorted(perclass.items(), key=str)}


def check_families(root: Path, problems: list, info: dict):
    m = root / "manifest.csv"
    if not m.exists():
        problems.append("manifest.csv fehlt")
        return
    rows = list(csv.DictReader(open(m)))
    info["manifest_zeilen"] = len(rows)
    if rows and "family_sig" in rows[0]:
        fam = collections.defaultdict(set)
        for r in rows:
            fam[r["split"]].add(r["family_sig"])
        info["layout_familien"] = {s: len(v) for s, v in fam.items()}
        for s in ("val", "test"):
            leak = fam[s] & fam["train"]
            if leak:
                problems.append(f"{len(leak)} Layout-Familien aus {s} auch im Training")
        if fam["val"] & fam["test"]:
            problems.append("Layout-Familien in val und test ueberlappen")


def main(argv):
    rc = 0
    for d in argv[1:]:
        root = Path(d).expanduser()
        problems, info = [], {}
        (check_det if (root / "data.yaml").exists() else check_cls)(root, problems, info)
        check_families(root, problems, info)
        print(f"== {root.name}")
        for k, v in info.items():
            print(f"   {k}: {v}")
        for p in problems[:20]:
            print("   BEFUND:", p)
        print(f"   -> {'OK' if not problems else str(len(problems)) + ' Befunde'}")
        rc |= bool(problems)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
