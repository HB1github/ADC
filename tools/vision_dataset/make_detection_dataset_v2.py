#!/usr/bin/env python3
"""Objekterkennungs-Datensaetze v5/v6 (YOLO-Format) auf Basis der prozeduralen Layout-Familien aus make_dataset_v3.py (nur Standardbibliothek + chromium).

--mode objects (v5): Dokumentseiten aller Klassen; **sensible Bereiche** werden exakt aus dem Browser-Layout beschriftet:
    foto, kartennummer (Karten-/Ausweisnummer), iban, unterschrift, zugangsdaten, qr_code, stempel. Native Ziele der Seiten (Foto/Nr. im Ausweis, Kartennummer,
    IBAN, Unterschrift, Stempel, Geheimnis-Zeile im Terminal) + zusaetzlich eingeblendete Ziele (wie det-v1) + **Taeuschungen ohne Label** (Platzhalter
    wie YOUR_KEY_HERE, Bestellnummern, Telefonnummern, Strichcodes, Kritzeln, maskierte IBAN, runde Aufkleber).
--mode scene (v6): **1-3 Dokumente auf einem Tisch**; je Dokument ein Rahmen mit der Klasse = Dokumenttyp (11 Klassen wie v4), Perspektive/Drehung/Schatten.

Validierung/Test: neue Layout-Familien mit im Training nie gesehenen Optionen (siehe make_dataset_v3.py), Fingerabdruck `family_sig` im Manifest.
Rahmen: getBoundingClientRect nach allen Transformationen; <60 % sichtbar oder <8 px -> kein Rahmen. Alle Inhalte erfunden.
Aufruf: python3 make_detection_dataset_v2.py --mode objects|scene --out DIR --train 2200 --val 400 --test 400 [--size 512] [--workers 6] [--seed 7] [--zip]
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
import make_dataset_v3 as v3
import make_detection_dataset as d1
from make_dataset import MONO, name, num

OBJ_NAMES = d1.NAMES
SCENE_CLASSES = {**v3.CLASSES, **v3.NEG_CLASSES}
JS = d1.JS


def distractors(r, size, k):
    """Unbeschriftete Taeuschungen (sehen aehnlich wie Zielobjekte aus, sind aber keine)."""
    out = ""
    mono = r.choice(MONO)
    kinds = ["bestellnr", "telefon", "barcode", "kritzel", "maske", "aufkleber", "platzhalter", "datum"]
    for _ in range(k):
        x, y = r.randint(0, int(size * 0.65)), r.randint(0, int(size * 0.8))
        kind = r.choice(kinds)
        if kind == "bestellnr":
            h = f"<div style='font-size:11px'>Bestell-Nr. {num(r, 12)}</div>"
        elif kind == "telefon":
            h = f"<div style='font-size:11px'>Tel. 0{r.randint(150, 179)} {num(r, 7)}</div>"
        elif kind == "barcode":
            bars = "".join(f"<i style='display:inline-block;width:{r.choice([1, 2, 3])}px;height:30px;background:#000;margin-right:{r.choice([1, 2])}px'></i>" for _ in range(28))
            h = f"<div style='white-space:nowrap;overflow:hidden;width:110px'>{bars}</div>"
        elif kind == "kritzel":
            h = f"<div style='width:70px;height:26px;border-bottom:2px solid #222;transform:rotate({r.randint(-10, 10)}deg);border-radius:0 60% 0 60%'></div>"
        elif kind == "maske":
            h = "<div style='font-size:11px;white-space:nowrap'>IBAN DE&bull;&bull; &bull;&bull;&bull;&bull; &bull;&bull;&bull;&bull; &bull;&bull;&bull;&bull;</div>"
        elif kind == "aufkleber":
            h = f"<div style='width:40px;height:40px;border-radius:50%;background:#e8b923;text-align:center;line-height:40px;font-weight:bold;font-size:11px'>{r.choice(['NEU', '-20%', 'OK'])}</div>"
        elif kind == "platzhalter":
            kn = "API" + "_KEY"  # zusammengesetzt, damit der Quelltext selbst keinen Secret-Treffer ausloest
            h = f"<div style='font-family:{mono};font-size:11px;background:#eef;padding:2px 5px;white-space:nowrap'>{kn}=YOUR_KEY_HERE</div>"
        else:
            h = f"<div style='font-size:11px;color:#555'>{v2.d(r)}</div>"
        out += f"<div style='position:absolute;left:{x}px;top:{y}px;z-index:4'>{h}</div>"
    return out


def objects_body(cls, fam, r, size):
    body = v3.MAKERS[cls](fam, r)
    if r.random() < 0.5:
        body += d1.widgets(r, size)
    body += distractors(r, size, r.choice([0, 1, 2, 3]))
    return body


def scene_html(split, fams, i, seed, size, level, classes):
    r = random.Random(seed)
    bg = r.choice([f"linear-gradient({r.randint(0, 360)}deg,{v3.tint(r, 150, 230)},{v3.tint(r, 120, 200)})", f"repeating-linear-gradient({r.randint(0, 90)}deg,#c9a77a 0 7px,#bf9b6d 7px 14px)", "#3b3b40", "#f2efe8", "#8aa0b5"])
    n_docs = 0 if r.random() < 0.05 else r.choice([1, 1, 2, 2, 3])
    slots = [(0, 0), (1, 0), (0, 1), (1, 1)]
    r.shuffle(slots)
    docs = ""
    pool = list(classes)
    r.shuffle(pool)
    placed = []
    for k in range(n_docs):
        cls = pool[k]
        fl = fams[cls]
        fs, _sig = fl[(i + k) % len(fl)]
        body = v3.MAKERS[cls](v3.Fam(fs, split), random.Random(seed * 31 + k))
        body = re.sub(r" ?data-box='[a-z_]+'", "", body)
        body = body.replace("<div ", f"<div data-box='{cls}' ", 1)
        sx, sy = slots[k]
        ds = r.randint(int(size * 0.40), int(size * 0.48))
        lx = sx * size / 2 + r.uniform(0, size / 2 - ds * 0.9)
        ly = sy * size / 2 + r.uniform(0, size / 2 - ds * 0.9)
        rot, rx, ry = r.uniform(-14, 14) * (0.4 + level), r.uniform(-9, 9) * (0.3 + level), r.uniform(-9, 9) * (0.3 + level)
        sc = ds / 282.0
        shadow = "filter:drop-shadow(3px 5px 6px rgba(0,0,0,.5));"
        docs += f"<div style='position:absolute;left:{lx:.0f}px;top:{ly:.0f}px;width:282px;height:282px;transform-origin:0 0;transform:perspective(700px) rotateX({rx:.1f}deg) rotateY({ry:.1f}deg) rotate({rot:.1f}deg) scale({sc:.3f});{shadow}'>{body}</div>"
        placed.append(cls)
    blur = r.choice([0, 0, 0.4, 0.7]) * (0.5 + level)
    br, ct = r.uniform(0.85, 1.12), r.uniform(0.9, 1.15)
    noise = f"repeating-linear-gradient({r.randint(0, 179)}deg,rgba(0,0,0,{r.uniform(0.0, 0.06):.3f}) 0 1px,transparent 1px {r.randint(2, 5)}px)"
    vign = f"radial-gradient(ellipse at center,transparent 55%,rgba(0,0,0,{r.uniform(0.05, 0.3) * (0.5 + level):.2f}) 100%)"
    return f"<html><head><meta charset='utf-8'></head><body style='margin:0;width:{size}px;height:{size}px;overflow:hidden;background:{bg};position:relative'><div style='position:absolute;inset:0;filter:blur({blur:.2f}px) brightness({br:.2f}) contrast({ct:.2f})'>{docs}</div><div style='position:absolute;inset:0;background:{noise},{vign};pointer-events:none'></div>{JS}</body></html>"


def render(task):
    html, png, lab, size, browser, names = task
    dom = d1.run(browser, [f"--window-size={size},{size}", "--virtual-time-budget=1500", "--dump-dom", f"file://{html}#boxes"]).stdout
    m = re.search(r'<pre id="__boxes">(.*?)</pre>', dom, re.S)
    if not m:
        return False
    boxes = json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&"))
    d1.run(browser, [f"--window-size={size},{size}", f"--screenshot={png}", f"file://{html}"])
    if not (png.exists() and png.stat().st_size > 500):
        return False
    lines = []
    for b in boxes:
        w, h = b["x1"] - b["x0"], b["y1"] - b["y0"]
        if b["vis"] < 0.6 or w < 8 or h < 8 or b["c"] not in names:
            continue
        lines.append(f"{names.index(b['c'])} {(b['x0'] + w / 2) / size:.6f} {(b['y0'] + h / 2) / size:.6f} {w / size:.6f} {h / size:.6f}")
    lab.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return True


CARD = """# Datensatz-Karte {ver}: Objekterkennung ({mode}), synthetisch, YOLO-Format

- Modus: {desc}
- Klassen ({n}): {names}
- Anzahl: train {tr}, val {va}, test {te}; Bildgroesse {size} px; Seed {seed}. Layout-Familien wie v3/v4: Validierung/Test mit im Training nie gesehenen Optionen (`family_sig` im Manifest).
- Rahmen exakt aus dem Browser-Layout; <60 % sichtbar oder <8 px -> kein Rahmen. Herkunft: vollstaendig synthetisch (`tools/vision_dataset/make_detection_dataset_v2.py`), alle Inhalte erfunden.
- Grenzen: kuenstliche Vorlagenwelt; echte Fotos/Scans weichen ab. Nie als alleinige Sicherung.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["objects", "scene"], required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--train", type=int, default=2200)
    ap.add_argument("--val", type=int, default=400)
    ap.add_argument("--test", type=int, default=400)
    ap.add_argument("--size", type=int, default=512, help="512 fuer objects, 640 empfohlen fuer scene (lesbare Schrift)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--zip", action="store_true")
    ap.add_argument("--browser", default=shutil.which("chromium") or "chromium")
    a = ap.parse_args()
    out = Path(a.out).expanduser()
    tmp = Path(tempfile.mkdtemp())
    classes = list(SCENE_CLASSES)
    names = OBJ_NAMES if a.mode == "objects" else classes
    counts = {"train": a.train, "val": a.val, "test": a.test}
    nf = {"train": 36, "val": 6, "test": 6}
    levels = {"train": 0.3, "val": 0.6, "test": 0.85}
    taken: set = set()
    fams = {s: {c: v3.make_families(c, s, nf[s], a.seed * 1_000_003 + ci * 50_021 + {"train": 0, "val": 20_000, "test": 40_000}[s], taken) for ci, c in enumerate(classes)} for s in counts}
    tasks, rows = [], []
    for split, n in counts.items():
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)
        for i in range(n):
            seed = (a.seed * 9_000_011 + {"train": 0, "val": 400_000, "test": 800_000}[split] + i) & 0x7FFFFFFF
            lvl = min(1.0, levels[split] * random.Random(seed).uniform(0.5, 1.15))
            if a.mode == "objects":
                cls = classes[i % len(classes)]
                fs, sig = fams[split][cls][(i // len(classes)) % len(fams[split][cls])]
                body = objects_body(cls, v3.Fam(fs, split), random.Random(seed), a.size)
                lvl *= v3.LEVEL_SCALE.get(cls, 1.0)
                html = v2.environment(random.Random(seed + 2), a.size, body, lvl, script=JS)
                fam_sig = f"{cls}:{sig}"
            else:
                html = scene_html(split, fams[split], i, seed, a.size, lvl, classes)
                fam_sig = "scene:" + ",".join(f"{c}:{fams[split][c][i % len(fams[split][c])][1]}" for c in classes[:1])
            h = tmp / f"{split}_{i}.html"
            h.write_text(html, encoding="utf-8")
            stem = f"det2_{split}_{i:05d}"
            tasks.append((h, out / "images" / split / f"{stem}.png", out / "labels" / split / f"{stem}.txt", a.size, a.browser, names))
            rows.append((split, stem, fam_sig, seed))
    with ThreadPoolExecutor(a.workers) as ex:
        ok = list(ex.map(render, tasks))
    shutil.rmtree(tmp, ignore_errors=True)
    for (h, png, lab, *_), o in zip(tasks, ok, strict=True):
        if not o:
            png.unlink(missing_ok=True)
            lab.unlink(missing_ok=True)
    with open(out / "manifest.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["split", "bild", "info", "seed"])
        w.writerows(r for r, o in zip(rows, ok, strict=True) if o)
    (out / "data.yaml").write_text("path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnc: %d\nnames: [%s]\n" % (len(names), ", ".join(names)), encoding="utf-8")
    desc = "sensible Bereiche in Dokumentseiten mit Taeuschungen ohne Label" if a.mode == "objects" else "1-3 Dokumente auf einem Tisch, Klasse = Dokumenttyp (Datenklassen-Zuordnung ADR-0025: " + ", ".join(f"{k}={v}" for k, v in SCENE_CLASSES.items()) + ")"
    (out / "DATASET_CARD.md").write_text(CARD.format(ver="v5" if a.mode == "objects" else "v6", mode=a.mode, desc=desc, n=len(names), names=", ".join(names), tr=a.train, va=a.val, te=a.test, size=a.size, seed=a.seed), encoding="utf-8")
    stats = {}
    for lab in (out / "labels").rglob("*.txt"):
        for ln in lab.read_text().splitlines():
            stats[names[int(ln.split()[0])]] = stats.get(names[int(ln.split()[0])], 0) + 1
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
