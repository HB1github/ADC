import json
import sys
from itertools import product

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import QAOAAnsatz
from qiskit.quantum_info import SparsePauliOp, Statevector
from qiskit_aer.primitives import EstimatorV2
from scipy.optimize import minimize

# Modelle aus docs/iteration-0/research/03_MODELL_ROUTING_MATRIX.md (Kosten/Latenz/Qualität grob geschätzt)
MODELS = {
    "qwen3.5:9b": dict(local=True, price=0.0, latency=3.0, quality=0.90),
    "gemma4:e4b": dict(local=True, price=0.0, latency=1.0, quality=0.70),
    "gpt-oss-20b": dict(local=False, price=0.4, latency=1.5, quality=0.80),
}
ALLOWED = {"Public": set(MODELS), "Internal": {"qwen3.5:9b", "gemma4:e4b"}, "Confidential": {"qwen3.5:9b", "gemma4:e4b"}}
TASKS = [("klassifizieren", "Public", 0.2), ("zusammenfassen", "Internal", 0.5),
         ("recherche", "Public", 0.8), ("analyse", "Confidential", 1.0)]  # (Name, Datenklasse, Qualitätsbedarf)
W_COST, W_LAT, W_Q, A, B = 1.0, 0.3, 2.0, 5.0, 1.5


def build_qubo(penalty=True):
    var = [(t, m) for t, (_, cls, _) in enumerate(TASKS) for m in MODELS if m in ALLOWED[cls]]
    n = len(var)
    lin, quad, const = np.zeros(n), {}, 0.0
    for i, (t, m) in enumerate(var):
        p = MODELS[m]
        lin[i] += W_COST * p["price"] + W_LAT * p["latency"] + W_Q * TASKS[t][2] * (1 - p["quality"])
    for t in range(len(TASKS) if penalty else 0):  # genau ein Modell je Task
        idx = [i for i, (tt, _) in enumerate(var) if tt == t]
        const += A
        for i in idx:
            lin[i] -= A
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                quad[(idx[a], idx[b])] = quad.get((idx[a], idx[b]), 0) + 2 * A
    for i, (t, m) in enumerate(var):  # GPU-Swap: verschiedene lokale Modelle in einem Lauf
        for j, (t2, m2) in enumerate(var):
            if i < j and t != t2 and m != m2 and MODELS[m]["local"] and MODELS[m2]["local"]:
                quad[(i, j)] = quad.get((i, j), 0) + B
    return var, lin, quad, const


def qubo_cost(bits, lin, quad, const):
    return const + float(np.dot(lin, bits)) + sum(w * bits[i] * bits[j] for (i, j), w in quad.items())


def to_ising(n, lin, quad, const):
    terms, off = [], const
    for i, a in enumerate(lin):
        off += a / 2
        terms.append(("Z", [i], -a / 2))
    for (i, j), b in quad.items():
        off += b / 4
        terms += [("Z", [i], -b / 4), ("Z", [j], -b / 4), ("ZZ", [i, j], b / 4)]
    return SparsePauliOp.from_sparse_list(terms, num_qubits=n).simplify(), off


def feasible(bits, var):
    return all(sum(b for b, (t, _) in zip(bits, var) if t == k) == 1 for k in range(len(TASKS)))


def groups(var):
    return [[i for i, (t, _) in enumerate(var) if t == k] for k in range(len(TASKS))]


def xy_mixer(var):
    terms = []
    for g in groups(var):
        for a in range(len(g)):
            for b in range(a + 1, len(g)):
                terms += [("XX", [g[a], g[b]], 0.5), ("YY", [g[a], g[b]], 0.5)]
    return SparsePauliOp.from_sparse_list(terms, num_qubits=len(var))


def one_hot_start(var):
    qc = QuantumCircuit(len(var))
    for g in groups(var):
        qc.x(g[0])
    return qc


def solve(reps, seed=7, restarts=4, xy=False):
    var, lin, quad, const = build_qubo(penalty=not xy)
    n = len(var)
    h, off = to_ising(n, lin, quad, const)
    all_bits = list(product([0, 1], repeat=n))
    costs = {b: qubo_cost(b, lin, quad, const) for b in all_bits}
    best_bits = min((b for b in costs if feasible(b, var)), key=costs.get)
    kw = dict(mixer_operator=xy_mixer(var), initial_state=one_hot_start(var)) if xy else {}
    ansatz = QAOAAnsatz(h, reps=reps, **kw).decompose(reps=3)
    est = EstimatorV2(options={"backend_options": {"seed_simulator": seed}})
    rng = np.random.default_rng(seed)
    energy = lambda x: float(est.run([(ansatz, h, x)]).result()[0].data.evs) + off
    res = min((minimize(energy, rng.uniform(0, np.pi, 2 * reps), method="COBYLA") for _ in range(restarts)),
              key=lambda r: r.fun)
    probs = Statevector(ansatz.assign_parameters(res.x)).probabilities_dict()
    probs = {tuple(int(c) for c in k[::-1]): p for k, p in probs.items()}
    top = max(probs, key=probs.get)
    return {
        "mixer": "xy" if xy else "x", "p": reps, "qubits": n,
        "optimum": costs[best_bits], "uniform_random": float(np.mean(list(costs.values()))),
        "qaoa_expected": res.fun,
        "P_optimum": probs.get(best_bits, 0.0),
        "P_feasible": sum(p for b, p in probs.items() if feasible(b, var)),
        "top_choice_cost": costs[top], "top_choice_is_optimum": top == best_bits,
        "optimal_routing": {TASKS[t][0]: m for b, (t, m) in zip(best_bits, var) if b},
    }


def main():
    for r in (solve(p, xy=xy) for xy in (False, True) for p in (1, 2, 3)):
        r.pop("optimal_routing")
        print(json.dumps(r))


if __name__ == "__main__":
    sys.exit(main())
