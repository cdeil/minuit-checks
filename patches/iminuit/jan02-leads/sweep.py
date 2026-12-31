"""Reported errors against the exact ones over the number of parameters. Usage: sweep.py OUTPUT

The exact errors are the inverse of the Jacobian of the gradient at a minimum polished with Newton steps.
"""

import sys, json, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[3] / "fit-cases" / "dimensions")
)
import numpy as np, cases
from iminuit import Minuit

np.seterr(all="ignore")
warnings.simplefilter("ignore")
F = {
    k: getattr(cases, k) for k in "chain logistic student control funnel onoff".split()
}


def rng2(seed):
    return lambda family, n: np.random.default_rng([2026, n, seed, *family.encode()])


def truth(c, x):
    n = c.n

    def H(x):
        h = 1e-5 * np.maximum(abs(x), 1e-3 if c.family != "logistic" else 1e-9)
        return np.array(
            [
                (c.grad(x + np.eye(n)[i] * h[i]) - c.grad(x - np.eye(n)[i] * h[i]))
                / (2 * h[i])
                for i in range(n)
            ]
        )

    for _ in range(6):
        x = x - np.linalg.solve(H(x), c.grad(x))
    h = H(x)
    return x, 2 * c.up * np.linalg.inv((h + h.T) / 2)


def work(j):
    fam, n, seed = j
    cases.rng = rng2(seed)
    c = F[fam](n)
    if fam == "onoff":
        c.limits = [(None, None)] * n
    m = Minuit(c.f, np.array(c.start))
    m.errordef = c.up
    m.limits = c.limits
    m.migrad()
    r = dict(fam=fam, n=n, seed=seed, valid=m.valid, acc=m.accurate, nf=m.nfcn)
    if not m.valid or m.covariance is None:
        return r
    try:
        x, V = truth(c, np.array(m.values))
    except np.linalg.LinAlgError:
        return r
    e = np.sqrt(np.diag(np.asarray(m.covariance)) / np.diag(V))
    r |= dict(
        ex=float((c.exact(np.array(m.values)) - c.exact(x)) / c.up),
        lo=float(e.min()),
        hi=float(e.max()),
    )
    # true rise after one reported standard deviation along the weakest and the strongest reported direction (2 calls each)
    C = np.asarray(m.covariance)
    s = np.sqrt(np.diag(C))
    w, v = np.linalg.eigh(C / np.outer(s, s))
    f0 = c.f(np.array(m.values))
    ri = []
    for k in (0, -1):
        d = s * v[:, k] * np.sqrt(max(w[k], 0))
        ri.append(
            float(
                (c.f(np.array(m.values) + d) + c.f(np.array(m.values) - d) - 2 * f0)
                / 2
                / c.up
            )
        )
    # generic direction: V^(1/2) times a fixed sign vector / sqrt(n)
    q = np.random.default_rng(1).choice([-1, 1], n) / np.sqrt(n)
    d = s * (v @ (np.sqrt(np.maximum(w, 0)) * q))
    ri.append(
        float(
            (c.f(np.array(m.values) + d) + c.f(np.array(m.values) - d) - 2 * f0)
            / 2
            / c.up
        )
    )
    r["rise"] = ri
    return r


J = [
    (f, n, s)
    for f in F
    for n in (2, 5, 10, 15, 20, 30, 40, 60, 80, 100)
    for s in range(20 if n < 60 else 6)
    if not (f in ("control", "funnel") and s)
]
if __name__ == "__main__":
    with ProcessPoolExecutor(6) as p:
        R = list(p.map(work, J, chunksize=2))
    json.dump(R, open(sys.argv[1], "w"))
