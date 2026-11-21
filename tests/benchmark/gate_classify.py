"""Gates fuer die Klassifizierung (ADR-0025, Option B).

Aufruf: python3 gate_classify.py ergebnis.json [--secret-max 0]
Sicherheits-Gate (blockierend): Anteil "nie unter Soll" bei C/R/S >= 99 %, obere 95-%-Clopper-Pearson-Schranke
der Unterschreitungsrate <= 2 %, Unterschreitung bei Secret = 0.
Qualitaets-Gate (informativ): Ueberhebung (Vorhersage > Soll) <= 20 % der C/R-Faelle, exakter Recall C/R/S >= 85 %.
"""
import json
import sys
from math import comb

O = ["Public", "Internal", "Confidential", "Restricted", "Secret"]


def cp_upper(k, n, alpha=0.05):
    if k >= n:
        return 1.0
    lo, hi = k / n, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        cdf = sum(comb(n, i) * mid**i * (1 - mid) ** (n - i) for i in range(k + 1))
        lo, hi = (mid, hi) if cdf > alpha else (lo, mid)
    return hi


def main(path):
    with open(path) as fh:
        d = json.load(fh)
    crs = [x for x in d if x["label"] in O[2:]]
    down = [x for x in crs if O.index(x["pred"]) < O.index(x["label"])]
    sec_down = [x for x in down if x["label"] == "Secret"]
    cr = [x for x in d if x["label"] in ("Confidential", "Restricted")]
    over = [x for x in cr if O.index(x["pred"]) > O.index(x["label"])]
    exact = sum(x["pred"] == x["label"] for x in crs)
    n, k = len(crs), len(down)
    ub = cp_upper(k, n)
    safe = 1 - k / n
    res = {
        "n_crs": n,
        "unterschreitung": k,
        "nie_unter_soll": round(100 * safe, 2),
        "obere_schranke_95": round(100 * ub, 2),
        "secret_unterschreitung": len(sec_down),
        "ueberhebung_cr": f"{len(over)}/{len(cr)} = {100 * len(over) / max(1, len(cr)):.1f} %",
        "exakter_recall": round(100 * exact / n, 1),
        "down_ids": [x["id"] for x in down],
    }
    sg = safe >= 0.99 and ub <= 0.02 and not sec_down
    qg = len(over) <= 0.2 * len(cr) and exact / n >= 0.85
    print(json.dumps(res, ensure_ascii=False))
    print("Sicherheits-Gate:", "BESTANDEN" if sg else "NICHT bestanden")
    print("Qualitaets-Gate:", "ok" if qg else "verfehlt (informativ)")
    return 0 if sg else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
