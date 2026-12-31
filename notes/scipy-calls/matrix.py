"""Compare nfev, njev and nhev of scipy.optimize.minimize with the calls that really happen.

python matrix.py                 summary table and every wrong cell
python matrix.py --all           every cell
"""

import sys
import warnings
from collections import Counter

import numpy as np
import scipy
from scipy.optimize import (
    BFGS,
    Bounds,
    LinearConstraint,
    NonlinearConstraint,
    minimize,
)

NO_DERIVATIVE = ["Nelder-Mead", "Powell", "COBYLA", "COBYQA"]
GRADIENT = ["CG", "BFGS", "L-BFGS-B", "TNC", "SLSQP"]
NEEDS_HESSIAN = ["dogleg", "trust-ncg", "trust-exact", "trust-krylov"]
BOUNDS = ["Nelder-Mead", "Powell", "L-BFGS-B", "TNC", "SLSQP", "COBYLA", "COBYQA"]
BOUNDS += ["trust-constr"]
CONSTRAINTS = ["COBYLA", "COBYQA", "SLSQP", "trust-constr"]
FINITE = ["2-point", "3-point", "cs"]
X0 = np.array([-1.2, 1.0])


class Stop(Exception):
    pass


def derivatives(method):
    """Combinations of jac and hess that the method accepts."""
    if method in NO_DERIVATIVE:
        return [("none", "none")]
    if method in GRADIENT:
        return [(j, "none") for j in ["none", *FINITE, "call", "True"]]
    if method == "Newton-CG":
        hess = ["none", "call", "hessp", *FINITE]
        return [(j, h) for j in ["call", "True"] for h in hess]
    if method == "trust-constr":
        hess = ["none", "call", "hessp", "BFGS"]
        out = [(j, h) for j in ["none", *FINITE, "call", "True"] for h in hess]
        return out + [("call", h) for h in FINITE]
    hess = ["call"]
    if method in ("trust-ncg", "trust-krylov"):
        hess += ["hessp", "BFGS", *FINITE]
    return [(j, h) for j in ["call", "True"] for h in hess]


def situations(method):
    yield from ["plain", "callback", "maxiter", "nan"]
    if method in ("Nelder-Mead", "Powell", "COBYQA"):
        yield "maxfev"
    if method in ("L-BFGS-B", "TNC"):
        yield "maxfun"
    if method in BOUNDS:
        yield "bounds"
    if method in ("L-BFGS-B", "TNC", "SLSQP"):
        yield "one fixed"
        yield "all fixed"
    if method in CONSTRAINTS:
        yield "linear"
        yield "nonlinear"


def run(method, jac, hess, situation):
    n = Counter()

    def value(x):
        # Rosenbrock, or a function that is NaN for x[0] > 0
        if situation == "nan" and np.real(x[0]) > 0:
            return np.nan
        return 100 * (x[1] - x[0] ** 2) ** 2 + (1 - x[0]) ** 2

    def gradient(x):
        d = x[1] - x[0] ** 2
        return np.array([-400 * x[0] * d - 2 * (1 - x[0]), 200 * d])

    def hessian(x):
        return np.array(
            [
                [1200 * x[0] ** 2 - 400 * x[1] + 2, -400 * x[0]],
                [-400 * x[0], 200],
            ]
        )

    def f(x):
        n["f"] += 1
        return (value(x), gradient(x)) if jac == "True" else value(x)

    def g(x):
        n["g"] += 1
        return gradient(x)

    def h(x):
        n["h"] += 1
        return hessian(x)

    def hp(x, p):
        n["h"] += 1
        return hessian(x) @ p

    def con(x):
        n["c"] += 1
        return x[0] + x[1]

    kwargs = {"options": {}}
    if jac != "none":
        kwargs["jac"] = {"call": g, "True": True}.get(jac, jac)
    if hess == "hessp":
        kwargs["hessp"] = hp
    elif hess != "none":
        kwargs["hess"] = {"call": h, "BFGS": BFGS()}.get(hess, hess)
    if situation == "maxiter":
        kwargs["options"]["maxiter"] = 5
    if situation in ("maxfev", "maxfun"):
        kwargs["options"][situation] = 12
    if situation == "callback":
        kwargs["callback"] = lambda x, *state: None
    if situation == "bounds":
        kwargs["bounds"] = Bounds([-2, -2], [0.5, 2])
    if situation == "one fixed":
        kwargs["bounds"] = Bounds([-2, 1], [2, 1])
    if situation == "all fixed":
        kwargs["bounds"] = Bounds(X0, X0)
    if situation == "linear":
        kwargs["constraints"] = LinearConstraint([[1, 1]], -10, 1)
    if situation == "nonlinear":
        kwargs["constraints"] = NonlinearConstraint(con, -10, 1)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = minimize(f, X0, method=method, **kwargs)
    return n, r


def verdict(reported, real, called):
    """`called` tells whether the user passed this function."""
    if not called:
        # reported number of finite difference derivatives, no user function to compare
        return "-" if reported is None else "no user function"
    if reported is None:
        return "ok (no key, no calls)" if real == 0 else "missing"
    if reported == real:
        return "ok"
    return "too small" if reported < real else "too large"


def main():
    print(f"SciPy {scipy.__version__}, NumPy {np.__version__}\n")
    cells = []
    for method in [*NO_DERIVATIVE, *GRADIENT, "Newton-CG", "trust-constr", *NEEDS_HESSIAN]:
        for jac, hess in derivatives(method):
            for s in situations(method):
                name = f"{method} jac={jac} hess={hess} {s}"
                try:
                    n, r = run(method, jac, hess, s)
                except Exception as e:
                    v = f"raised {type(e).__name__}: {e}"
                    cells.append((method, jac, hess, s, "-", None, None, v))
                    continue
                for key, k, called in (
                    ("nfev", "f", True),
                    ("njev", "f" if jac == "True" else "g", jac in ("call", "True")),
                    ("nhev", "h", hess in ("call", "hessp")),
                ):
                    v = verdict(r.get(key), n[k], called)
                    cells.append((method, jac, hess, s, key, r.get(key), n[k], v))
                if s == "nonlinear":
                    c = r.get("constr_nfev")
                    v = verdict(c[0] if c else None, n["c"], True)
                    cells.append((method, jac, hess, s, "constr_nfev", c and c[0], n["c"], v))

    # what iminuit passes: an optional gradient function, and hess or hessp functions
    direct = [c for c in cells if c[1] in ("none", "call") and c[2] in ("none", "call", "hessp")]
    for title, some in (("All combinations", cells), ("Only what iminuit can pass", direct)):
        checked = [c for c in some if c[-1] not in ("-", "no user function")]
        bad = [c for c in checked if c[-1].startswith(("missing", "too"))]
        print(f"{title}: {len(bad)} of {len(checked)} cells wrong\n")

    total = Counter()
    for m, j, h, s, key, rep, real, v in cells:
        v = v if not v.startswith("raised") else "raised"
        total[m, key, v] += 1
    print("| Method | Counter | Verdict | Cells |\n|---|---|---|---:|")
    for (m, key, v), c in total.items():
        if v != "-":
            print(f"| {m} | {key} | {v} | {c} |")
    print("\n| Method | jac | hess | Situation | Counter | Reported | Real | Verdict |")
    print("|---|---|---|---|---|---:|---:|---|")
    for m, j, h, s, key, rep, real, v in cells:
        if "--all" in sys.argv or v.startswith(("missing", "too", "raised")):
            print(f"| {m} | {j} | {h} | {s} | {key} | {rep} | {real} | {v} |")


if __name__ == "__main__":
    main()
