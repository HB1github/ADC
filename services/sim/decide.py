import numpy as np

import game
from sim import load, share, simulate, summary

OWN = {  # Strategie: (Preisfaktor, Zusatzkosten, Nachfrage-Boost)
    "Preis halten": (1.0, 0.0, 0.0),
    "Preis senken": (None, 0.0, 0.0),
    "Marketing": (1.0, None, None),
}


def own_params(P, name):
    p, c, b = OWN[name]
    return (P["preis_senken"] if p is None else p,
            P["marketing_kosten_monat"] if c is None else c,
            P["marketing_zusatz_nachfrage"] if b is None else b)


def strategy_table(P, seed=1, p_comp=1.0):
    """Je Strategie und Marktszenario: Kennzahlen aus Monte-Carlo."""
    rows = {}
    for name in OWN:
        pm, c, b = own_params(P, name)
        for sc, d in P["markt"].items():
            rows[(name, sc)] = summary(simulate(P, d, pm, p_comp, c, b, seed))
    return rows


def criteria(P, rows):
    names, scs = list(OWN), list(P["markt"])
    ev = {n: sum(P["markt_p"][s] * rows[(n, s)]["mean"] for s in scs) for n in names}
    maximin = {n: min(rows[(n, s)]["mean"] for s in scs) for n in names}
    best = {s: max(rows[(n, s)]["mean"] for n in names) for s in scs}
    regret = {n: max(best[s] - rows[(n, s)]["mean"] for s in scs) for n in names}
    ruin = {n: sum(P["markt_p"][s] * rows[(n, s)]["ruin"] for s in scs) for n in names}
    return {"erwartung": ev, "maximin": maximin, "max_regret": regret, "ruin": ruin}


def price_game(P, seed=2, demand=None):
    """2x2-Spiel Preis halten/senken (ich) gegen Wettbewerber. Wettbewerber-Auszahlung: einfacher Umsatz (ANNAHME)."""
    d = demand or P["markt"]["basis"]
    ps = [1.0, P["preis_senken"]]
    A, B = np.zeros((2, 2)), np.zeros((2, 2))
    for i, pm in enumerate(ps):
        for j, pc in enumerate(ps):
            A[i, j] = summary(simulate(P, d, pm, pc, 0, 0, seed))["mean"]
            B[i, j] = P["monate"] * d * (1 - share(pm, pc, P["preis_empfindlichkeit"])) * pc * P["auftragswert_median"]
    return A, B
