"""Cross-check profile centers and levels with native-coordinate score equations.

The production oracle eliminates or transforms coordinates analytically. Here
SciPy solves the unconstrained score components in each free native coordinate;
the likelihood is evaluated afresh at 60 decimal digits.
"""

import argparse
import json
from decimal import Decimal, localcontext
from pathlib import Path

import numpy as np
from oracles import CONTOUR_UP, UP, Fit
from panel import cases
from scipy.optimize import brentq, root
from scipy.special import expit


def objective(fit, p):
    with localcontext() as ctx:
        ctx.prec = 60
        x = tuple(Decimal(float(v)) for v in p)
        a = x[0]
        if fit.kind == "poisson-trend":
            b = x[1]
            return sum(
                eta.exp() - k * eta
                for k, eta in zip(fit.counts, (a - b, a, a + b), strict=True)
            )
        if fit.kind == "binomial":
            logits = (a,)
        else:
            c, g = x[1:]
            b = (c.exp() - (-c).exp()) / 2
            logits = (a, a + b, a - b + g)
        return sum(
            n * (1 + eta.exp()).ln() - k * eta
            for n, k, eta in zip(fit.trials, fit.counts, logits, strict=True)
        )


def score(fit, p):
    a = p[0]
    if fit.kind == "binomial":
        return np.asarray(fit.trials) * expit(a) - fit.counts
    if fit.kind == "poisson-trend":
        b = p[1]
        left, middle, right = np.exp([a - b, a, a + b]) - fit.counts
        return np.asarray((left + middle + right, right - left))
    b = np.sinh(p[1])
    u, v, w = np.asarray(fit.trials) * expit([a, a + b, a - b + p[2]]) - fit.counts
    return np.asarray((u + v + w, np.cosh(p[1]) * (v - w), w))


def conditional(fit, start, fixed):
    work = np.asarray(start).copy()
    for i, v in fixed.items():
        work[i] = v
    free = [i for i in range(len(work)) if i not in fixed]
    if free:

        def residual(q):
            work[free] = q
            return score(fit, work)[free]

        if len(free) == 1:
            origin = work[free[0]]
            radius = 0.25
            while (
                residual([origin - radius])[0] > 0 or residual([origin + radius])[0] < 0
            ):
                radius *= 2
            result = [
                brentq(lambda q: residual([q])[0], origin - radius, origin + radius)
            ]
        else:
            result = root(residual, work[free], tol=1e-11).x
        if max(abs(residual(result))) > 2e-8:
            raise RuntimeError(f"Native score did not vanish: {fit} {fixed}: {result}")
    return work


def verify_case(fit, start, evidence, out):
    with localcontext() as ctx:
        ctx.prec = 60
        center = conditional(fit, start, {})
        value = objective(fit, center)
        out["centers checked"] += 1
        out["largest center discrepancy"] = max(
            out["largest center discrepancy"],
            float(max(abs(center - np.asarray(fit.center())))),
        )

        def gap(fixed):
            return float(objective(fit, conditional(fit, center, fixed)) - value)

        for i in range(len(start)):
            for sign in (-1, 1):
                expected = fit.endpoint(i, sign)
                observed = gap({i: expected})
                out["endpoints checked"] += 1
                out["largest endpoint profile rise discrepancy"] = max(
                    out["largest endpoint profile rise discrepancy"], abs(observed - UP)
                )

        if len(start) >= 2:
            for d0, d1 in ((1.0, 0.3), (-0.5, 1.0), (-1.0, -0.5)):

                def fixed(distance, d0=d0, d1=d1):
                    return {0: center[0] + distance * d0, 1: center[1] + distance * d1}

                def residual(distance):
                    return gap(fixed(distance)) - CONTOUR_UP

                radius = 0.25
                while residual(radius) < 0:
                    radius *= 2
                distance = brentq(residual, 0.0, radius)
                residual = fit.gap(fixed(distance)) - CONTOUR_UP
                out["contour rays checked"] += 1
                out["largest contour profile rise discrepancy"] = max(
                    out["largest contour profile rise discrepancy"], abs(residual)
                )

        if evidence:
            i = evidence["parameter"]
            actual = evidence["trial"]
            upper = evidence["sign"] == 1
            bracket = sorted(
                (center[i], evidence["exact_endpoint"] + (0.25 if upper else -0.25))
            )
            independent_endpoint = brentq(
                lambda t: gap({i: t}) - UP, *bracket, xtol=2e-13
            )
            width = independent_endpoint - center[i]
            return {
                "numeric_center": float(center[i]),
                "numeric_endpoint": independent_endpoint,
                "numeric_signed_displacement_error": float(
                    (actual["displacement"] - width) / abs(width)
                ),
                "numeric_reported_endpoint_level_over_up": gap({i: actual["endpoint"]})
                / UP,
            }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    output = dict.fromkeys(
        (
            "centers checked",
            "endpoints checked",
            "contour rays checked",
            "largest center discrepancy",
            "largest endpoint profile rise discrepancy",
            "largest contour profile rise discrepancy",
        ),
        0,
    )
    for fit, i, start, _ in cases("holdout", 48):
        if i in (0, 1, 2, 15, 16, 17, 33, 34, 35):
            verify_case(fit, start, None, output)
    records = json.loads(args.results.read_text())
    output["witnesses"] = {}
    for split, witnesses in records["witnesses"].items():
        for label, recorded in witnesses.items():
            if "side" not in recorded:
                continue
            fit = Fit(
                recorded["model"], tuple(recorded["counts"]), tuple(recorded["trials"])
            )
            output["witnesses"][split + " " + label] = verify_case(
                fit, recorded["start"], recorded["side"], output
            )
    assert output["largest center discrepancy"] < 2e-8, output
    assert output["largest endpoint profile rise discrepancy"] < 2e-8, output
    assert output["largest contour profile rise discrepancy"] < 2e-8, output
    print(json.dumps(output, indent=2))
