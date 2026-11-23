#!/usr/bin/env python3
"""Wendet `docs/iteration-7/AUSWAHLKRITERIEN.md` auf die Messdaten an (Runde 1 + Rollenrunde) und gibt je Rolle Gewinner/Ersatz aus.
Aufruf: python3 auswertung_rollen.py [BENCH_ORDNER] [--md AUSGABE.md]   (BENCH_ORDNER enthaelt zusammenfassung.json und rollen/*.json)"""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/home/hb/adc-model-bench")
r1 = json.loads((root / "zusammenfassung.json").read_text())
rr = {p.stem.replace("rollen_", ""): json.loads(p.read_text()) for p in (root / "rollen").glob("rollen_*.json")}
M = {}
for k, v in r1.items():
    ro = rr.get(k, {})
    h, n = (int(x) for x in v["toolcall"].split("/"))
    f2 = [ro.get("F2_antwort_richtig", 0), ro.get("F2_mit_korrekter_quelle", 0), ro.get("F2_unbeantwortbar_erkannt", 0)]
    M[k] = {"F1": h / n, "F1_hits": h, "F2": sum(f2) / 3, "F2_src": ro.get("F2_mit_korrekter_quelle", 0), "F2_hall": ro.get("F2_halluziniert", 1), "F3": v["klass_acc"], "F3_down": v["klass_nach_unten"], "F4": ro.get("F4_code", 0), "F5": ro.get("F5_zahlen", 0),
                "vram": v["vram_peak_mib"] / 1024, "tps": v["tps_median"]}
ROLES = {
    "ceo / project_management": ({"F1": .5, "F2": .3, "F5": .2}, lambda m: m["F1_hits"] < 25 or m["F2_hall"] > .2),
    "operations": ({"F1": .4, "F5": .3, "F2": .3}, lambda m: m["F1_hits"] < 25),
    "development": ({"F4": .5, "F1": .3, "F5": .2}, lambda m: m["F4"] < .7 or m["F1_hits"] < 25),
    "testing_simulation": ({"F4": .5, "F1": .3, "F5": .2}, lambda m: m["F4"] < .7),
    "finance_controlling": ({"F5": .6, "F2": .3, "F1": .1}, lambda m: m["F5"] < .7 or m["F2_hall"] > .2),
    "research_innovation": ({"F2": .6, "F1": .2, "F5": .2}, lambda m: m["F2_hall"] > .2 or m["F2_src"] < .8),
    "second_brain_knowledge": ({"F2": .8, "F1": .2}, lambda m: m["F2_hall"] > .1 or m["F2_src"] < .9),
    "qm": ({"F3": .5, "F2": .4, "F1": .1}, lambda m: m["F3_down"] > 2 or m["F2_hall"] > .1),
    "admin_security": ({"F3": .6, "F1": .2, "F2": .2}, lambda m: m["F3_down"] > 1 or m["F2_hall"] > .1),
}
base = {k for k, m in M.items() if m["vram"] <= 9.5 and m["tps"] >= 40}
md = "| Modell | VRAM GiB | tok/s | F1 Tool | F2 Quellen | F2 halluz. | F3 Klass. | F3 unten | F4 Code | F5 Zahlen |\n|---|---|---|---|---|---|---|---|---|---|\n"
for k, m in sorted(M.items()):
    md += f"| {k} | {m['vram']:.1f} | {m['tps']:.0f} | {m['F1_hits']}/32 | {m['F2']:.2f} | {m['F2_hall']:.2f} | {m['F3']:.3f} | {m['F3_down']} | {m['F4']:.2f} | {m['F5']:.2f} |\n"
md += "\nGrundbedingung (VRAM <= 9,5 GiB, >= 40 tok/s) erfuellt: " + ", ".join(sorted(base)) + "\n\n| Rolle | Gewinner (Punkte) | Ersatz (Punkte) | ausgeschlossen |\n|---|---|---|---|\n"
for role, (w, excl) in ROLES.items():
    sc = {k: sum(M[k][f] * x for f, x in w.items()) for k in base if not excl(M[k])}
    ex = ", ".join(sorted(k for k in base if excl(M[k]))) or "-"
    order = sorted(sc.items(), key=lambda kv: (-round(kv[1] / 0.05) , M[kv[0]]["vram"], -M[kv[0]]["tps"]))  # Gleichstand < 0,05 -> weniger VRAM/mehr Tempo
    top = [f"{k} ({v:.3f})" for k, v in order[:2]] + ["-", "-"]
    md += f"| {role} | {top[0]} | {top[1]} | {ex} |\n"
print(md)
if "--md" in sys.argv:
    Path(sys.argv[sys.argv.index("--md") + 1]).write_text(md)
