#!/usr/bin/env python3
"""Praezisionsprobe fuer die Secret-Stimme: altes gegen neues Prompt ueber alle bisherigen Sets.

Das ist **keine** neue Messung und kein Holdout-Verbrauch: dieselben Texte, nur die eine
Modellfrage (SECRET_PROBE) alt und neu. Sie kann die Endklasse nur in eine Richtung
beeinflussen - `secret_probe` hebt hoechstens auf Secret an -, deshalb genuegt dieser
Ausschnitt, um eine Prompt-Veraenderung auf Rueckstufung echter Secrets zu pruefen.

Kennzahlen je Prompt:
    treffer     Label Secret, Probe sagt true   (muss bleiben, sonst echtes Secret verloren)
    verpasst    Label Secret, Probe sagt false
    falsch      Label != Secret, Probe sagt true (Blockade ohne Grund)
    unklar      keine verwertbare Antwort

Aufruf:
    tools/secret_probe_check.py --sets 'h*-texts.jsonl' --prompt-file /tmp/neu.txt
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
# liest die Produktionskonstante, kein zweiter Prompttext
from ncm_probe import rust_const

CLASSIFY_RS = ROOT / "services/adc-core/src/router/classify.rs"


def current_prompt() -> str:
    return rust_const("SECRET_PROBE", CLASSIFY_RS.read_text(encoding="utf-8"))


def ask(prompt: str, text: str, url: str, model: str) -> bool | None:
    body = json.dumps({
        "model": model, "prompt": f"{prompt}\n\nText:\n<<<\n{text}\n>>>\nAntwort:",
        "stream": False, "think": False,
        "options": {"num_predict": 64, "temperature": 0, "seed": 0},
    }).encode("utf-8")
    req = urllib.request.Request(url.rstrip("/") + "/api/generate", data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = str(json.loads(resp.read().decode("utf-8", "replace")).get("response", ""))
    except (OSError, ValueError):
        return None
    start, end = raw.find("{"), raw.rfind("}")
    if not (0 <= start < end):
        return None
    try:
        val = json.loads(raw[start:end + 1]).get("secret")
    except ValueError:
        return None
    return val if isinstance(val, bool) else None


def load_cases(pattern: str) -> list[dict]:
    rows = []
    for name in sorted(glob.glob(str(ROOT / pattern))):
        for line in Path(name).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            r["set"] = Path(name).stem.split("-")[0]
            rows.append(r)
    return rows


def stats(rows: list[dict], prompt: str, url: str, model: str, workers: int) -> dict:
    def one(r):
        return ask(prompt, r["text"], url, model)

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        answers = list(pool.map(one, rows))
    out = {"treffer": 0, "verpasst": 0, "falsch": 0, "unklar": 0}
    per_set: dict[str, dict[str, int]] = {}
    for r, ans in zip(rows, answers):
        is_secret_label = r["label"] == "Secret"
        key = ("treffer" if ans else "verpasst") if is_secret_label else ("falsch" if ans else "ok")
        if ans is None:
            key = "unklar"
        out[key] = out.get(key, 0) + 1
        s = per_set.setdefault(r["set"], {"faelle": 0, "secret_label": 0, "treffer": 0, "falsch": 0})
        s["faelle"] += 1
        s["secret_label"] += int(is_secret_label)
        s["treffer"] += int(key == "treffer")
        s["falsch"] += int(key == "falsch")
    out["sekunden"] = round(time.perf_counter() - t0, 1)
    out["pro_set"] = per_set
    return out


def line(name: str, s: dict) -> str:
    return (f"{name:8} treffer={s['treffer']:4} verpasst={s['verpasst']:3} "
            f"falsch={s['falsch']:4} unklar={s['unklar']:3} ({s['sekunden']} s)")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sets", default="h*-texts.jsonl")
    ap.add_argument("--url", default="http://10.0.2.100:11434")
    ap.add_argument("--model", default="gemma4:e4b")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--prompt-file", default="", help="neues Prompt; leer = nur alt messen")
    ap.add_argument("--only-secret-labels", action="store_true")
    ap.add_argument("--skip-alt", action="store_true", help="nur das neue Prompt messen (alt liegt vor)")
    ap.add_argument("--json", default="")
    args = ap.parse_args(argv[1:])

    rows = load_cases(args.sets)
    if not rows:
        raise SystemExit("keine Texte gefunden")
    old = current_prompt()
    res: dict[str, dict] = {}
    if not args.skip_alt:
        res["alt"] = stats(rows, old, args.url, args.model, args.workers)
        print(line("alt", res["alt"]))
    if args.prompt_file:
        new = Path(args.prompt_file).read_text(encoding="utf-8").strip()
        res["neu"] = stats(rows, new, args.url, args.model, args.workers)
        print(line("neu", res["neu"]))
    secret_total = sum(1 for r in rows if r["label"] == "Secret")
    print(f"Faelle {len(rows)}, davon Label Secret {secret_total}")
    if "neu" in res and "alt" in res:
        d_secret = res["neu"]["treffer"] - res["alt"]["treffer"]
        d_falsch = res["neu"]["falsch"] - res["alt"]["falsch"]
        print(f"Differenz: echte Secrets verloren {(-d_secret):+d}, falsche Secrets {d_falsch:+d}")
    if "neu" in res:
        print("pro Set:", dict(sorted(res["neu"]["pro_set"].items())))
    if args.json:
        Path(args.json).write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
