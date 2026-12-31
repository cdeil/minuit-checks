"""NaN against +inf outside the domain of 840 random likelihoods in 1 to 20 parameters.

rates: Poisson with linear rates. width: normal sample with a free width. root: variance-stabilized counts.
"""

import warnings
import numpy as np
from scipy.optimize import minimize
from iminuit import Minuit

np.seterr(all="ignore")
warnings.simplefilter("ignore")


def rates(r, n):
    a = (
        np.maximum(
            0, 1 - abs(np.linspace(0, max(n - 1, 1), 5 * n)[:, None] - np.arange(n))
        )
        if n > 1
        else np.ones((5, 1))
    )
    y = r.poisson(a @ r.uniform(1, 30, n)) + 1
    f = lambda x: np.sum(a @ x) - y @ np.log(a @ x)
    return f, r.uniform(1, 150, n), 0.5, [(1e-9, None)] * n


def width(r, n):
    # normal sample: mean model linear, last parameter is sigma: log(negative) is NaN
    if n < 2:
        d = r.normal(0, 2, 30)
        f = lambda x: 30 * np.log(x[0]) + 0.5 * np.sum(d * d) / x[0] ** 2
        return f, r.uniform(0.2, 20, 1), 0.5, [(1e-6, None)]
    X = np.c_[np.ones(20 * n), r.normal(size=(20 * n, n - 2))]
    d = X @ r.normal(size=n - 1) + r.normal(0, 0.5, 20 * n)
    f = lambda x: (
        len(d) * np.log(x[-1]) + 0.5 * np.sum((d - X @ x[:-1]) ** 2) / x[-1] ** 2
    )
    return (
        f,
        np.r_[r.normal(0, 2, n - 1), r.uniform(0.2, 10)],
        0.5,
        [(None, None)] * (n - 1) + [(1e-6, None)],
    )


def root(r, n):
    # sqrt of a parameter combination that is defined on a half-space, minimum up to 0.3 from the border
    c = r.uniform(0.05, 3, n)
    f = lambda x: np.sum((np.sqrt(x) - np.sqrt(c)) ** 2 * r0)
    r0 = r.uniform(1, 100, n)
    return f, r.uniform(0.1, 20, n), 1.0, [(0, None)] * n


out = []
for name, fam in dict(rates=rates, width=width, root=root).items():
    for n in (1, 2, 3, 5, 10, 20):
        for seed in range(60 if n < 10 else 20):
            r = np.random.default_rng([seed, n, len(name)])
            f, x0, up, lim = fam(r, n)
            # reference: domain limits, best of several fits
            best = np.inf
            for s in (x0,):
                q = minimize(
                    lambda x: (lambda v: v if np.isfinite(v) else 1e300)(f(x)),
                    s,
                    method="L-BFGS-B",
                    bounds=lim,
                )
                best = min(best, q.fun)
                mm = Minuit(f, s)
                mm.errordef = up
                mm.limits = lim
                mm.migrad()
                best = min(best, mm.fval if np.isfinite(mm.fval) else np.inf)
            row = dict(f=name, n=n, s=seed)
            for tag, g in (
                ("nan", f),
                ("inf", lambda x: (lambda v: np.inf if np.isnan(v) else v)(f(x))),
            ):
                nn = [0, 0, 0]

                def h(x):
                    nn[0] += 1
                    nn[1] += not np.all(np.isfinite(x))
                    v = g(x)
                    nn[2] += not np.isfinite(v)
                    return v

                for st in (0, 1, 2):
                    nn[:] = [0, 0, 0]
                    m = Minuit(h, x0)
                    m.errordef = up
                    m.strategy = st
                    m.migrad()
                    cr = dict(
                        valid=m.valid,
                        acc=m.accurate,
                        ok=bool(m.valid and (m.fval - best) / up < 0.01),
                        fval=m.fval,
                        n=nn[0],
                        badx=nn[1],
                        bad=nn[2],
                    )
                    if st == 1 and m.valid:
                        m.hesse()
                        cr["hv"] = m.valid
                        if m.valid and n <= 5:
                            m.minos()
                            cr["mv"] = sum(e.is_valid for e in m.merrors.values())
                            cr["mn"] = n
                            cr["me"] = [
                                (e.lower, e.upper, e.lower_valid, e.upper_valid)
                                for e in m.merrors.values()
                            ]
                    row[f"{tag}{st}"] = cr
            out.append(row)

for st in (0, 1, 2):
    for name in ("rates", "width", "root"):
        R = [x for x in out if x["f"] == name and x[f"nan{st}"]["bad"] > 0]
        a = [x[f"nan{st}"] for x in R]
        b = [x[f"inf{st}"] for x in R]
        print(
            st,
            name,
            "fits that met NaN",
            len(R),
            "ok nan/inf",
            sum(x["ok"] for x in a),
            sum(x["ok"] for x in b),
            "gain",
            sum(q["ok"] > p["ok"] for p, q in zip(a, b)),
            "lost",
            sum(q["ok"] < p["ok"] for p, q in zip(a, b)),
            "valid-wrong",
            sum(x["valid"] > x["ok"] for x in a),
            sum(x["valid"] > x["ok"] for x in b),
            "calls",
            sum(x["n"] for x in a),
            sum(x["n"] for x in b),
            "nan-coord calls",
            sum(x["badx"] for x in a),
            sum(x["badx"] for x in b),
            "minos valid",
            sum(x.get("mv", 0) for x in a),
            "/",
            sum(x.get("mn", 0) for x in a),
            sum(x.get("mv", 0) for x in b),
            "/",
            sum(x.get("mn", 0) for x in b),
        )
