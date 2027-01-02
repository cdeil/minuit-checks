# direct: can a sampled point leave the bounds? 1. arithmetic of the C++ rewrite (by hand, NumPy), 2. today's scipy.optimize.direct
import numpy as np, scipy
from scipy.optimize import direct
print("scipy", scipy.__version__)
def walk(lo, hi, side, R):
    lo, hi = R(lo), R(hi); rng = R(hi - lo); off = R(lo / rng); phys = lambda c: R(R(c + off) * rng)
    c = R(0.5); th = [R(1)]; den = R(1); out = []
    for k in range(1, 60):
        if R is np.float32: th.append(R(th[-1] / R(3)))
        else: den = R(den * R(3)); th.append(R(R(1) / den))
        d = th[k]; h = R(R(1.5) * d)
        if not ((R(c + d) != c or R(c - d) != c) and (phys(R(c + h)) != phys(c) or phys(R(c - h)) != phys(c))): return k, out
        if phys(R(c + d)) == phys(c) and phys(R(c - d)) == phys(c): p = phys(c)
        c = R(c - d) if side < 0 else R(c + d); p = phys(c)
        if p < lo or p > hi: out.append((k, float(p)))
    return k, out
r = np.random.default_rng(0); B = [(0, 1), (-1, 1), (-5, 5), (0, 10), (1, 2), (0.1, 0.7), (-1e16, -1.)]
for R in (np.float32, np.float64):
    for b in B:
        res = [walk(*b, s, R) for s in (-1, 1)]
        print(R.__name__, b, [f"stops at depth {k}, outside: {o[:1]}" for k, o in res])
    n = sum(bool(walk(*sorted(r.normal(size=2) * 10), s, R)[1]) for _ in range(1000) for s in (-1, 1)); print(R.__name__, "random bounds: runs to a corner that leave the bounds", n, "of 2000")
out = 0; worst = 0; ret = 0
for s in range(300):
    lo, hi = sorted(r.normal(size=2) * 10); P = []
    for sign in (1, -1):
        def f(x): P.append(x[0]); return sign * x[0]
        q = direct(f, [(lo, hi)], maxiter=200, maxfun=2000, vol_tol=0, len_tol=0, eps=1e-12); P2 = np.array(P); bad = (P2 < lo) | (P2 > hi); out += bad.any(); ret += not lo <= q.x[0] <= hi
print("scipy.optimize.direct (float64, tolerances 0): runs with a call outside", out, "of 600, results outside", ret)
P = []; q = direct(lambda x: (P.append(x[0]), x[0])[1], [(0, 1)], vol_tol=0, len_tol=0, maxfun=5000, maxiter=1000); print("bounds (0, 1): min x called", min(P), "result", q.x, q.message)
out = 0
for s in range(300):
    lo, hi = sorted(r.normal(size=2) * 10)
    for sign in (1, -1):
        P = []; direct(lambda x: (P.append(x[0]), sign * x[0])[1], [(lo, hi)]); P = np.array(P); out += ((P < lo) | (P > hi)).any()
print("default tolerances: runs with a call outside", out, "of 600")
