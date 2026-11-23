import json
import sys
from itertools import product

import numpy as np
from qiskit import qasm3
from qiskit.circuit.library import QAOAAnsatz
from qiskit.quantum_info import SparsePauliOp
from qiskit_aer.primitives import EstimatorV2
from scipy.optimize import minimize

EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (0, 3)]


def cut_value(bits, edges):
    return sum(bits[i] != bits[j] for i, j in edges)


def brute_force(n, edges):
    return max(cut_value(b, edges) for b in product([0, 1], repeat=n))


def cost_hamiltonian(n, edges):
    return SparsePauliOp.from_sparse_list([("ZZ", [i, j], 0.5) for i, j in edges], num_qubits=n)


def run_qaoa(n, edges, reps=2, seed=7, restarts=8):
    h = cost_hamiltonian(n, edges)
    ansatz = QAOAAnsatz(h, reps=reps).decompose(reps=3)
    est = EstimatorV2(options={"backend_options": {"seed_simulator": seed}})
    rng = np.random.default_rng(seed)

    def energy(x):
        return float(est.run([(ansatz, h, x)]).result()[0].data.evs)

    res = min((minimize(energy, rng.uniform(0, np.pi, 2 * reps), method="COBYLA") for _ in range(restarts)), key=lambda r: r.fun)
    const = len(edges) * 0.5
    expected_cut = const - res.fun
    return {"expected_cut": expected_cut, "optimum": brute_force(n, edges),
            "ratio": expected_cut / brute_force(n, edges), "params": res.x.tolist(), "ansatz": ansatz.assign_parameters(res.x)}


def main():
    r = run_qaoa(6, EDGES)
    open("qaoa.qasm", "w").write(qasm3.dumps(r.pop("ansatz")))
    print(json.dumps(r))


if __name__ == "__main__":
    sys.exit(main())
