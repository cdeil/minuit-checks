"""Subproblem of trust-krylov against the exact solution, cold and after a hot start."""
import sys
import numpy as np
import scipy
from scipy.optimize._trlib import TRLIBQuadraticSubproblem as Q


def exact(H, g, radius):
    w, V = np.linalg.eigh(H)
    c = V.T @ g
    hi = max(0, -w[0]) + np.linalg.norm(g) / radius + 1
    lo = max(0, -w[0])
    with np.errstate(all="ignore"):
        f = lambda l: np.linalg.norm(np.where(c == 0, 0, c / (w + l)))
        if w[0] > 0 and f(0) <= radius:
            l = 0.0
        else:
            for _ in range(300):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if f(m) > radius else (lo, m)
            l = hi
        s = -np.where(c == 0, 0, c / (w + l))
    rest = radius**2 - s @ s
    if w[0] < 0 and rest > 0:  # hard case
        s[0] += np.sqrt(rest)
    return c @ s + 0.5 * s @ (w * s)


def value(H, g, s):
    return g @ s + 0.5 * s @ H @ s


print(scipy.__version__, scipy.__file__)
bad = {}
total = {}
for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 4000):
    r = np.random.default_rng(seed)
    n = int(r.integers(1, 9))
    A = r.normal(size=(n, n))
    kind = ("positive", "indefinite", "zero", "rank one", "g'Hg=0", "negative", "diag 0/1")[seed % 7]
    g = r.normal(size=n)
    H = {"positive": A @ A.T, "indefinite": A + A.T, "zero": 0 * A, "rank one": np.outer(A[0], A[0]), "g'Hg=0": A + A.T,
         "negative": -A @ A.T, "diag 0/1": np.diag(r.integers(0, 2, size=n).astype(float))}[kind]
    if kind == "g'Hg=0":
        H = H - np.outer(g, g) * (g @ H @ g) / (g @ g) ** 2
        H = (H + H.T) / 2
    if kind in ("zero", "diag 0/1") and r.integers(2):
        g = np.round(g * 2)
    if not g.any():
        continue
    junk = [np.full(s, 7.7) for s in range(1, 300) for _ in range(8)]
    del junk
    q = Q(np.zeros(n), lambda x: 0.0, lambda x: g, lambda x: H, None, tol_rel_i=1e-9, tol_rel_b=1e-9)
    radius = float(np.exp(r.normal()))
    for start in ("cold", "hot"):
        s, hits = q.solve(radius)
        e = exact(H, g, radius)
        k = (kind, start)
        total[k] = total.get(k, 0) + 1
        wrong = not np.linalg.norm(s) <= radius * (1 + 1e-5) or not value(H, g, s) <= 0.99 * e
        if wrong:
            bad.setdefault(k, []).append(seed)
        radius /= 2
for k in total:
    print(f"{k[0]:12s} {k[1]:5s} wrong {len(bad.get(k, [])):4d} of {total[k]}", bad.get(k, [])[:5])
