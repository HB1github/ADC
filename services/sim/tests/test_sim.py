import numpy as np

import decide
import game
import sim


def P0():
    P = sim.load()
    P.update(runs=200, ausfall_wahrscheinlichkeit=0, cloud_spike_p=0, hardware_ausfall_p=0,
             zahlungsverzug_monate=[0], zahlungsverzug_p=[1.0], auftragswert_sigma=1e-9, cloud_sigma=1e-9)
    return P


def test_zero_orders_cash_is_deterministic():
    P = P0()
    cash = sim.simulate(P, demand=0, seed=1)
    exp = P["startkapital"] - P["fixkosten_monat"] * np.arange(1, P["monate"] + 1) - P["cloud_median"] * np.arange(1, P["monate"] + 1)
    assert np.allclose(cash, exp, rtol=1e-6)


def test_payment_lag_drops_late_revenue():
    P = P0()
    P["zahlungsverzug_monate"] = [2]
    cash = sim.simulate(P, demand=6, seed=1)
    base = P["startkapital"] - (P["fixkosten_monat"] + P["cloud_median"]) * np.arange(1, 13)
    assert np.allclose(cash[:, :2], base[:2], rtol=1e-6)


def test_seed_reproducible():
    P = sim.load()
    assert np.allclose(sim.simulate(P, 6, seed=3, runs=100), sim.simulate(P, 6, seed=3, runs=100))


def test_more_demand_more_cash():
    P = sim.load()
    a, b = (sim.summary(sim.simulate(P, d, seed=1, runs=2000))["mean"] for d in (3, 9))
    assert b > a


def test_prisoners_dilemma_nash():
    A = [[3, 0], [5, 1]]
    assert game.pure_nash(A, np.array(A).T) == [(1, 1)]


def test_matching_pennies_mixed():
    A = [[1, -1], [-1, 1]]
    B = [[-1, 1], [1, -1]]
    assert game.pure_nash(A, B) == []
    p, q = game.mixed_nash_2x2(A, B)
    assert abs(p - 0.5) < 1e-9 and abs(q - 0.5) < 1e-9


def test_criteria_keys():
    P = sim.load()
    P["runs"] = 300
    cr = decide.criteria(P, decide.strategy_table(P))
    assert set(cr) == {"erwartung", "maximin", "max_regret", "ruin"} and set(cr["ruin"]) == set(decide.OWN)
