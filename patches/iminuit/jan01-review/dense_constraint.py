"""Accuracy of dense NormalConstraint penalties and gradients for mixed units."""

import mpmath as mp
import numpy as np

from iminuit.cost import NormalConstraint

mp.mp.dps = 80


def reference(cov, d):
    # Standardize in 80 digits first, so the reference does not depend on units.
    k = len(d)
    s = [mp.sqrt(mp.mpf(cov[i, i])) for i in range(k)]
    a = mp.matrix(k)
    for i in range(k):
        for j in range(k):
            a[i, j] = mp.mpf(cov[i, j]) / (s[i] * s[j])
    z = mp.matrix([mp.mpf(d[i]) / s[i] for i in range(k)])
    y = mp.lu_solve(a, z)
    return mp.fdot(z, y), [2 * y[i] / s[i] for i in range(k)], s


def main():
    rng = np.random.default_rng(2)
    print("condition | units | worst value error | worst gradient error | nonfinite | rejected")
    for cond in (1, 1e4, 1e8, 1e12):
        for units in (0, 5, 10, 60, 80, 150):
            wv = wg = 0.0
            nonfinite = rejected = 0
            for _ in range(100):
                q, _ = np.linalg.qr(rng.normal(size=(4, 4)))
                c = q @ np.diag(np.geomspace(1, 1 / cond, 4)) @ q.T
                u = 10.0 ** rng.uniform(-units, units, 4)
                c = (c + c.T) / 2 * np.outer(u, u)
                d = rng.normal(size=4) * u
                with np.errstate(all="ignore"):
                    try:
                        con = NormalConstraint("abcd", np.zeros(4), c)
                    except (ValueError, np.linalg.LinAlgError):
                        rejected += 1
                        continue
                    v, g = con(*d), con.grad(*d)
                rv, rg, s = reference(c, d)
                if not (np.isfinite(v) and np.all(np.isfinite(g))):
                    nonfinite += 1
                    continue
                wv = max(wv, float(abs(v - rv) / rv))
                norm = max(abs(x * y) for x, y in zip(rg, s, strict=True))
                wg = max(wg, *(float(abs(a - b) * t / norm) for a, b, t in zip(g, rg, s, strict=True)))
            print(f"{cond:g} | 1e+-{units} | {wv:.1e} | {wg:.1e} | {nonfinite} | {rejected}")


main()
