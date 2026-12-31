"""Measure MINOS endpoints and eight-point contours against double precision."""

import argparse
import json
import runpy
import warnings
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

source = (
    Path(__file__).resolve().parents[2]
    / "audit-2026-12-30/probes/minos-precision-float32.py"
)
probe = runpy.run_path(str(source))
make, fit = probe["make"], probe["fit"]


def profile(kind, seed, ref):
    """Independent double-precision conditional optimum at fixed first two coordinates."""
    f, _, _, _ = make(kind, seed, np.float64)
    if kind == "gauss":
        return f
    if kind == "expdecay":
        # The remaining parameter is a linear intercept. The three values of
        # this quadratic give its minimum without fitting the intercept.
        def decay(amp, tau):
            a, b, c = (f(amp, tau, z) for z in (-1.0, 0.0, 1.0))
            return b - (c - a) ** 2 / (8 * (a + c - 2 * b))

        return decay

    assert kind == "poisson"
    k = np.arange(30)
    rng = np.random.default_rng(seed)
    n = rng.poisson(20 + 80 * np.exp(-0.5 * ((k - 15) / 3.0) ** 2))
    start = np.asarray(list(ref.values)[2:])

    def poisson(b, s):
        def objective(p):
            mu, sig = p
            z = (k - mu) / sig
            signal = s * np.exp(-0.5 * z * z)
            lam = b + signal
            t = (1 - n / lam) * signal * z / sig
            return np.sum(lam - n * np.log(lam)), np.array([t.sum(), t @ z])

        r = minimize(
            objective,
            start,
            jac=True,
            method="L-BFGS-B",
            bounds=[(None, None), (0.5, 10.0)],
            options={"ftol": 1.0e-14, "gtol": 1.0e-9, "maxls": 64},
        )
        # The examples have interior solutions. Fail if the independent check is unreliable.
        if not (
            0.5 < r.x[1] < 10
            and np.max(np.abs(r.jac)) < 1.0e-4
            and np.isclose(r.fun, f(b, s, *r.x), atol=1e-10, rtol=0)
        ):
            raise ValueError((seed, b, s, r))
        return r.fun

    return poisson


def measure(kind, first, count, save):
    diffs, widths, sides, points = [], [], [], []
    valid = fits = contours = calls = n = no_ref = contour_calls = 0
    for seed in range(first, first + count):
        ref = fit(kind, seed, np.float64, None)
        m = fit(kind, seed, np.float32, 1e-7)
        if not m.valid:
            continue
        fits += 1
        for name, me in m.merrors.items():
            n += 1
            if not me.is_valid:
                continue
            valid += 1
            if not (ref.valid and name in ref.merrors and ref.merrors[name].is_valid):
                no_ref += 1
                continue
            r = ref.merrors[name]
            delta = m.values[name] - ref.values[name]
            d = max(
                abs((delta + me.lower) / r.lower - 1),
                abs((delta + me.upper) / r.upper - 1),
            )
            s = max(abs(me.lower / r.lower - 1), abs(me.upper / r.upper - 1))
            w = abs((me.upper - me.lower) / (r.upper - r.lower) - 1)
            diffs.append(d)
            widths.append(w)
            sides.append(s)
            save.append(
                (
                    kind,
                    seed,
                    name,
                    d,
                    s,
                    m.values[name],
                    me.lower,
                    me.upper,
                    ref.values[name],
                    r.lower,
                    r.upper,
                )
            )
        before = m.nfcn
        calls += before
        pts = m.mncontour(0, 1, cl=0.68, size=8)
        contour_calls += m.nfcn - before
        if len(pts) == 9:
            contours += 1
            assert np.array_equal(pts[0], pts[-1]) and ref.valid
            prof = profile(kind, seed, ref)
            points.extend(
                abs((prof(*p) - ref.fval) / (-2 * m.errordef * np.log(0.32)) - 1)
                for p in pts[:-1]
            )
    print(
        f"{kind} fits={fits} valid={valid}/{n} no_ref={no_ref} endpoint={max(diffs, default=0):.5f} "
        f"error={max(sides, default=0):.5f} width={max(widths, default=0):.5f} outside3%={sum(d > 0.03 for d in diffs)} "
        f"calls={calls} contours={contours} contour_calls={contour_calls} level={max(points, default=0):.5f} "
        f"level_outside3%={sum(d > 0.03 for d in points)}",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--models", nargs="+", default=["gauss", "expdecay", "poisson"])
    args = parser.parse_args()
    out = []
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=RuntimeWarning)
        for kind in args.models:
            measure(kind, args.first, args.count, out)
    if args.save:
        args.save.write_text(json.dumps(out, allow_nan=False))
