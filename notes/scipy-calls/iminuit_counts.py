"""Compare nfcn, ngrad and nhessian after Minuit.scipy with the calls that really happen.

python iminuit_counts.py
"""

import itertools
import warnings
from collections import Counter

import numpy as np
import scipy
from scipy.optimize import LinearConstraint, NonlinearConstraint

import iminuit
from iminuit import Minuit

warnings.simplefilter("ignore")
NO_DERIVATIVE = ["Nelder-Mead", "Powell", "COBYLA", "COBYQA"]
GRADIENT = ["CG", "BFGS", "L-BFGS-B", "TNC", "SLSQP"]
HESSIAN = ["Newton-CG", "trust-constr", "dogleg", "trust-ncg", "trust-exact", "trust-krylov"]
LIMITS = ["Nelder-Mead", "Powell", "L-BFGS-B", "TNC", "SLSQP", "trust-constr", "COBYQA"]
CONSTRAINTS = ["COBYLA", "COBYQA", "SLSQP", "trust-constr"]


def value(x, y, z):
    return (x - 1) ** 2 + 10 * (y - x * x) ** 2 + (z - y) ** 2


def gradient(x, y, z):
    d = y - x * x
    return [2 * (x - 1) - 40 * x * d, 20 * d - 2 * (z - y), 2 * (z - y)]


def hessian(x, y, z):
    return np.array([[2 - 40 * (y - 3 * x * x), -40 * x, 0], [-40 * x, 22, -2], [0, -2, 2]])


def cases():
    for method in NO_DERIVATIVE + GRADIENT + HESSIAN:
        derivatives = [""] if method not in HESSIAN else []
        if method in GRADIENT:
            derivatives += ["g"]
        if method in HESSIAN:
            derivatives += ["gh"]
        if method in ("Newton-CG", "trust-constr", "trust-ncg", "trust-krylov"):
            derivatives += ["gp"]
        if method in ("Newton-CG", "trust-constr"):
            derivatives += ["g"]
        if method == "trust-constr":
            derivatives += [""]
        for d in derivatives:
            yield from itertools.product(
                [method],
                [d],
                [False, True],
                [False, True],
                [None, "fixed"],
                [None, *(["limits"] if method in LIMITS else [])],
                [None, *(["linear", "nonlinear"] if method in CONSTRAINTS else [])],
            )


def run(method, d, array, stops, fixed, limits, constraint):
    n = Counter()

    def wrap(name, f):
        def g(*args):
            n[name] += 1
            if stops and n["fcn"] == 7:
                raise RuntimeError("stop")
            return f(*args[0], *args[1:]) if array else f(*args)

        return g

    fcn = wrap("fcn", value)
    grad = wrap("grad", gradient) if "g" in d else None
    kwargs = {}
    if "h" in d:
        kwargs["hess"] = wrap("hess", hessian)
    if "p" in d:
        kwargs["hessp"] = wrap("hess", lambda *a: hessian(*a[:3]) @ a[3])
    if constraint == "linear":
        kwargs["constraints"] = LinearConstraint([1, 1, 1], -10, 2)
    if constraint == "nonlinear":
        con = (lambda p: p[0] + p[1]) if array else (lambda x, y, z: x + y)
        kwargs["constraints"] = NonlinearConstraint(con, -10, 1.5)
    start = [-0.5, 0.8, 0.3]
    m = Minuit(fcn, start, grad=grad) if array else Minuit(fcn, *start, grad=grad)
    m.fixed[2] = bool(fixed)
    if limits:
        m.limits[0] = (-2, 0.8)
    try:
        m.scipy(method=method, **kwargs)
    except RuntimeError as e:
        if str(e) != "stop":
            raise
    except ValueError as e:
        return str(e)
    counts = m.nfcn, m.ngrad, m.nhessian
    return counts, (n["fcn"], n["grad"], n["hess"]), (m.valid, m.fval, *m.values)


def main():
    print(f"iminuit {iminuit.__version__}, SciPy {scipy.__version__}")
    total, wrong, skipped = Counter(), Counter(), Counter()
    fits = {}
    for case in cases():
        r = run(*case)
        if isinstance(r, str):
            skipped[case[0], r] += 1
            continue
        fits[case] = r
        kind = "solver stopped by an exception" if case[3] else "normal end"
        for name, reported, real in zip(("nfcn", "ngrad", "nhessian"), *r[:2]):
            total[name, kind] += 1
            wrong[name, kind] += reported != real
    print("\n| Counter | Situation | Runs | Wrong |\n|---|---|---:|---:|")
    for k, v in total.items():
        print(f"| {k[0]} | {k[1]} | {v} | {wrong[k]} |")
    for k, v in skipped.items():
        print("not run:", *k, v)
    return fits


if __name__ == "__main__":
    main()
