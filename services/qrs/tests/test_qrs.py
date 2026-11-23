import qrs


def test_bruteforce_triangle():
    assert qrs.brute_force(3, [(0, 1), (1, 2), (0, 2)]) == 2


def test_hamiltonian_terms():
    h = qrs.cost_hamiltonian(6, qrs.EDGES)
    assert h.num_qubits == 6 and len(h) == len(qrs.EDGES)


def test_qaoa_beats_random():
    r = qrs.run_qaoa(6, qrs.EDGES, reps=2)
    assert r["expected_cut"] <= r["optimum"] + 1e-9
    assert r["ratio"] > len(qrs.EDGES) * 0.5 / r["optimum"]


def test_qaoa_deterministic():
    a = qrs.run_qaoa(6, qrs.EDGES, seed=1)["expected_cut"]
    b = qrs.run_qaoa(6, qrs.EDGES, seed=1)["expected_cut"]
    assert abs(a - b) < 1e-6


def test_routing_ising_matches_qubo():
    import numpy as np
    from qiskit.quantum_info import Statevector
    import routing
    var, lin, quad, const = routing.build_qubo()
    h, off = routing.to_ising(len(var), lin, quad, const)
    for bits in ([0] * len(var), [1] * len(var), [1, 0] * (len(var) // 2)):
        label = "".join(str(b) for b in bits[::-1])
        e = Statevector.from_label(label).expectation_value(h).real + off
        assert abs(e - routing.qubo_cost(bits, lin, quad, const)) < 1e-9


def test_routing_policy_filter():
    import routing
    var, *_ = routing.build_qubo()
    assert not any(m == "gpt-oss-20b" and routing.TASKS[t][1] != "Public" for t, m in var)


def test_xy_mixer_keeps_feasible():
    import routing
    r = routing.solve(1, restarts=1, xy=True)
    assert r["P_feasible"] > 0.999
