# /// script
# requires-python = ">=3.13"
# dependencies = ["iminuit==2.33.0", "numpy==2.5.5", "scipy==1.18.1", "nlopt==2.11.0"]
# ///
"""Can a different map replace explicit bounds? One restriction on a two-variable fit."""

import math
import sys
from collections import Counter
from itertools import product

import nlopt
from iminuit import Minuit
from scipy.optimize import least_squares, minimize

INF = math.inf
CASES = {
    "lower": INF,
    "finite": 4.0,
    "wide": 1e9,
    "huge": 1e14,
}
METHODS = (
    "minuit",
    "scaled",
    "local",
    "simple",
    "logistic",
    "inset",
    "fold",
    "lbfgsb",
    "lbfgsb60",
    "trf",
    "dogbox",
    "dogbox-gtol",
    "bobyqa",
)


def transform(method, w, start):
    """Return encode(x), decode(u) -> (x, dx/du). x is measured in step units."""
    if method in ("minuit", "scaled"):
        return lambda x: x, lambda u: (u, 1.0)
    if method in ("logistic", "inset"):
        margin = 1e-12 if method == "logistic" else 0.1

        def encode(x):
            if w == INF:
                x = max(margin, x)
                return math.log(math.expm1(x)) if x < 36 else x
            return math.log(max(margin, x)) - math.log(max(margin, w - x))

        def decode(u):
            e = math.exp(-abs(u))
            if w == INF:  # softplus
                return max(u, 0) + math.log1p(e), (1 if u >= 0 else e) / (1 + e)
            d = w * e / (1 + e)
            return (w - d if u > 0 else d), d / (1 + e)

        return encode, decode

    # Start near the lower or upper limit. Keep that choice during the fit.
    mirror = start > w / 2
    if w == INF:
        if method == "simple":
            return math.sqrt, lambda u: (u * u, 2 * u)
        if method == "local":

            def root(u):
                v = math.hypot(u, 1)
                return u * (u / (v + 1)), u / v

            return lambda x: math.sqrt(x * (x + 2)), root
        return lambda x: x, lambda u: (abs(u), math.copysign(1, u))

    # sine and piecewise quadratic both start with x ~ u**2.
    if method == "simple":
        mid = math.sqrt(w / 2)
    elif method == "local":
        mid = math.sqrt(w) * math.pi / 4
    else:
        mid = w / 2

    def encode(x):
        d = min(x, w - x)
        if method == "simple":
            t = math.sqrt(d)
        elif method == "local":
            t = math.sqrt(w) * math.asin(math.sqrt(d / w))
        else:
            t = d
        return (2 * mid - t) if (x > w / 2) != mirror else t

    def decode(u):
        t = abs(math.remainder(u, 4 * mid))
        sign = math.copysign(1, math.remainder(u, 4 * mid))
        far = t > mid
        if far:
            t = 2 * mid - t
        if method == "simple":
            d, slope = t * t, 2 * t
        elif method == "local":
            a = t / math.sqrt(w)
            d, slope = w * math.sin(a) ** 2, math.sqrt(w) * math.sin(2 * a)
        else:
            d, slope = t, 1.0
        return (w - d if mirror != far else d), (-sign if mirror else sign) * slope

    return encode, decode


def solve(method, width, target, step, start, curve, analytic):
    # All but stock Minuit receive x divided by a sensible starting step.
    unit = 1.0 if method == "minuit" else step
    w, s, h = width / unit, start / unit, step / unit
    data = []
    sigma = math.nan

    def terms(x, y):
        z = (x * unit - target) / step
        if curve:
            return z, y - 0.8 * math.asinh(z), 0.8 / math.hypot(1, z)
        return z, y - 0.8 * z, 0.8

    def cost(x, y):
        if not (0 <= x <= w and math.isfinite(x) and math.isfinite(y)):
            raise ValueError(f"Out of bounds {method} {x} {y} {w}")
        z, r, _ = terms(x, y)
        data.append(x * unit)
        return z * z + r * r

    def grad(x, y):
        z, r, c = terms(x, y)
        return (2 * (z - c * r) / h, 2 * r)

    if method in ("lbfgsb", "lbfgsb60"):

        def objective(p):
            return (cost(*p), grad(*p)) if analytic else cost(*p)

        fit = minimize(
            objective,
            [s, 1.0],
            jac=analytic,
            bounds=[(0, w), (None, None)],
            method="L-BFGS-B",
            options={"maxfun": 1000, "maxls": 60 if method == "lbfgsb60" else 20},
        )
        x, y = fit.x
        valid = fit.success
    elif method in ("trf", "dogbox", "dogbox-gtol"):

        def residuals(p):
            cost(*p)
            return terms(*p)[:2]

        def jac(p):
            return [[1 / h, 0.0], [-terms(*p)[2] / h, 1.0]]

        fit = least_squares(
            residuals,
            [s, 1.0],
            jac=jac if analytic else "2-point",
            bounds=([0.0, -INF], [w, INF]),
            method=method.split("-")[0],
            max_nfev=1000,
            **({"xtol": None, "ftol": None} if method == "dogbox-gtol" else {}),
        )
        x, y = fit.x
        valid = fit.success
    elif method == "bobyqa":
        solver = nlopt.opt(nlopt.LN_BOBYQA, 2)
        solver.set_lower_bounds([0.0, -INF])
        solver.set_upper_bounds([w, INF])
        solver.set_initial_step([1.0, 1.0])
        solver.set_xtol_abs([1e-8, 1e-8])
        solver.set_maxeval(1000)
        solver.set_min_objective(lambda p, _: cost(*p))
        try:
            x, y = solver.optimize([s, 1.0])
            valid = 0 < solver.last_optimize_result() < 5
        except nlopt.RoundoffLimited:
            return False, math.nan, math.nan, data[0], len(data), sigma, False
    else:
        encode, decode = transform(method, w, s)

        def f(u, y):
            return cost(decode(u)[0], y)

        def g(u, y):
            x, j = decode(u)
            gx, gy = grad(x, y)
            return gx * j, gy

        m = Minuit(f, encode(s), 1.0, grad=g if analytic else None)
        # Match the mean internal size of the two feasible physical steps.
        m.errors = (
            h
            if method in ("minuit", "scaled")
            else abs(encode(min(w, s + h)) - encode(max(0.0, s - h))) * 0.5,
            1.0,
        )
        if method in ("minuit", "scaled"):
            m.limits[0] = (0.0, w)
        m.migrad(ncall=1000, iterate=1, use_simplex=False)
        x, y = decode(m.values[0])[0], m.values[1]
        valid = m.valid
        if m.accurate and m.covariance is not None:
            sigma = abs(decode(m.values[0])[1]) * unit * math.sqrt(m.covariance[0, 0])
    z, r, _ = terms(x, y)
    zbest = (min(width, max(0.0, target)) - target) / step
    # Post-fit diagnostic. A single feasible direction in units of the supplied steps.
    # Kept separate from all solvers. It cannot certify optimality.
    gx, gy = grad(x, y)
    f = z * z + r * r
    lower = False
    for alpha in (1.0, 0.5, 0.25, 0.125):
        xt = max(0.0, min(w, x - alpha * h * h * gx))
        zt, rt, _ = terms(xt, y - alpha * gy)
        if zt * zt + rt * rt < f - 0.01:
            lower = True
            break
    return valid, x * unit, f - zbest * zbest, data[0], len(data), sigma, lower


def trials():
    for box, w in CASES.items():
        starts = (0.0, 1e-12, 0.3, 3.8)
        if w == 4.0:
            starts += (4.0,)
        if w > 4 and w < INF:
            starts += (0.8 * w, w)
        for t, step, s, c in product(
            (-1.5, -0.01, 0.0, 0.01, 0.3, 1.5, 3.99, 4.5),
            (0.1, 1.0),
            starts,
            (False, True),
        ):
            yield box, w, t, step, s, c


def check_transforms():
    # Inversion and chain rule on both sides, away from cusps and endpoint margins.
    for method, w in product(
        ("local", "simple", "fold", "logistic", "inset"), (4.0, 40.0, 1e9, 1e15, INF)
    ):
        for start in [0.0, w] if w < INF else [0.0]:
            encode, decode = transform(method, w, start)
            for x in [0.5, 1.5] if w == INF else [0.2 * w, 0.8 * w]:
                u = encode(x)
                dx, slope = decode(u)
                assert math.isclose(x, dx, rel_tol=1e-12)
                h = 1e-6 * max(1.0, abs(u))
                approx = (decode(u + h)[0] - decode(u - h)[0]) / (2 * h)
                assert math.isclose(approx, slope, rel_tol=1e-7)
            for u in (-1e4, -0.01, 0.0, 0.01, 1e4):
                assert 0 <= decode(u)[0] <= w


def main():
    check_transforms()
    print(
        "method analytic group total passed valid_miss caught false_alarm interior sigma calls lower finite wide huge"
    )
    for method in METHODS:
        for analytic in (True, False):
            if analytic and method == "bobyqa":
                continue
            scores = {k: Counter() for k in ("near", "far")}
            for box, w, t, step, s, c in trials():
                valid, x, excess, first, calls, sigma, lower = solve(
                    method, w, t, step, s, c, analytic
                )
                passed = bool(valid and -1e-8 <= excess <= 0.01 and 0 <= x <= w)
                bad = valid and not passed
                interior = min(t, w - t) >= step
                group = "far" if s > 4 else "near"
                acc = scores[group]
                acc.update(
                    n=1,
                    passed=int(passed),
                    bad=int(bad),
                    caught=int(bad and lower),
                    false=int(passed and lower),
                    interior=int(interior),
                    sigma=int(interior and passed and abs(sigma / step - 1) < 0.01),
                    calls=calls,
                )
                acc[box] += int(passed)
                if "--rows" in sys.argv:
                    print(
                        "trial",
                        method,
                        box,
                        t,
                        step,
                        s,
                        int(c),
                        int(valid),
                        int(passed),
                        x,
                        excess,
                        first,
                        calls,
                        sigma,
                        int(analytic),
                        group,
                        int(lower),
                        sep="\t",
                    )
            for group, acc in scores.items():
                assert acc["n"] == (544 if group == "near" else 128)
                assert acc["false"] == 0
                keys = [
                    "n",
                    "passed",
                    "bad",
                    "caught",
                    "false",
                    "interior",
                    "sigma",
                    "calls",
                ]
                totals = [acc[key] for key in (*keys, *CASES)]
                print(method, int(analytic), group, *totals, flush=True)


if __name__ == "__main__":
    main()
