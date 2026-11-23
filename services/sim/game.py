import numpy as np


def pure_nash(A, B):
    """A: Auszahlung Zeilenspieler, B: Spaltenspieler. Liefert [(i, j)]."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    return [(i, j) for i in range(A.shape[0]) for j in range(A.shape[1])
            if A[i, j] >= A[:, j].max() - 1e-12 and B[i, j] >= B[i, :].max() - 1e-12]


def mixed_nash_2x2(A, B):
    """Gemischtes Gleichgewicht (p = P(Zeile 0), q = P(Spalte 0)) oder None."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    dq = A[0, 0] - A[0, 1] - A[1, 0] + A[1, 1]
    dp = B[0, 0] - B[0, 1] - B[1, 0] + B[1, 1]
    if abs(dq) < 1e-12 or abs(dp) < 1e-12:
        return None
    q = (A[1, 1] - A[0, 1]) / dq
    p = (B[1, 1] - B[1, 0]) / dp
    return (float(p), float(q)) if 0 < p < 1 and 0 < q < 1 else None
