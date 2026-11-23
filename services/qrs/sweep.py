import json
import warnings
from multiprocessing import Pool

import numpy as np

import routing

warnings.filterwarnings("ignore")
SEEDS = range(1, 6)


def job(a):
    xy, p, s = a
    r = routing.solve(p, seed=s, xy=xy)
    return xy, p, r


if __name__ == "__main__":
    jobs = [(xy, p, s) for xy in (False, True) for p in (1, 2, 3) for s in SEEDS]
    with Pool() as pool:
        res = pool.map(job, jobs)
    out = []
    for xy in (False, True):
        for p in (1, 2, 3):
            rs = [r for x, q, r in res if x == xy and q == p]
            f = lambda k: (float(np.mean([r[k] for r in rs])), float(np.std([r[k] for r in rs])))
            out.append({"mixer": "xy" if xy else "x", "p": p, "seeds": len(rs), "qaoa_expected": f("qaoa_expected"),
                        "P_optimum": f("P_optimum"), "P_feasible": f("P_feasible"),
                        "top_is_optimum": sum(r["top_choice_is_optimum"] for r in rs),
                        "optimum": rs[0]["optimum"], "uniform_random": rs[0]["uniform_random"]})
    print(json.dumps(out))
