import json
from pathlib import Path

import numpy as np

K = 20  # max. Aufträge je Monat in der Simulation


def load(path=None):
    return json.loads(Path(path or Path(__file__).with_name("params.json")).read_text())


def share(p_me, p_comp, sens):
    return float(np.clip(0.5 + sens * (p_comp - p_me), 0.1, 0.9))


def simulate(P, demand, p_me=1.0, p_comp=1.0, extra_cost=0.0, demand_boost=0.0, seed=0, runs=None):
    rng = np.random.default_rng(seed)
    n, T = runs or P["runs"], P["monate"]
    lam = demand * share(p_me, p_comp, P["preis_empfindlichkeit"]) * (1 + demand_boost)
    orders = np.minimum(rng.poisson(lam, (n, T)), K)
    val = rng.lognormal(np.log(P["auftragswert_median"] * p_me), P["auftragswert_sigma"], (n, T, K))
    ok = (np.arange(K) < orders[..., None]) & (rng.random((n, T, K)) >= P["ausfall_wahrscheinlichkeit"])
    rev = (val * ok).sum(-1)
    lag = rng.choice(P["zahlungsverzug_monate"], (n, T), p=P["zahlungsverzug_p"])
    inflow = np.zeros((n, T))
    for d in P["zahlungsverzug_monate"]:
        for t in range(T - d):
            inflow[:, t + d] += np.where(lag[:, t] == d, rev[:, t], 0)
    cloud = rng.lognormal(np.log(P["cloud_median"]), P["cloud_sigma"], (n, T))
    cloud *= np.where(rng.random((n, T)) < P["cloud_spike_p"], P["cloud_spike_faktor"], 1)
    hw = np.where(rng.random((n, T)) < P["hardware_ausfall_p"], P["hardware_ausfall_kosten"], 0)
    cost = P["fixkosten_monat"] + extra_cost + cloud + hw
    cash = P["startkapital"] + np.cumsum(inflow - cost, axis=1)
    return cash


def summary(cash):
    fin = cash[:, -1]
    return {"mean": float(fin.mean()), "p5": float(np.percentile(fin, 5)), "p50": float(np.median(fin)),
            "p95": float(np.percentile(fin, 95)), "ruin": float((cash.min(1) < 0).mean())}
