"""Check the Newton oracle against an independent signed-deviance least-squares fit."""

import argparse
import os
import runpy
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from score import TARGET, Profile, read

research = Path(os.environ["MINUIT_RESEARCH"])
deviance = runpy.run_path(str(research / "check_levels.py"))["deviance"]


def minimize(model, fixed):
    point = np.array([15.0, 60.0, 14.0, 4.0])
    free = np.ones(4, dtype=bool)
    for index, value in fixed.items():
        free[index] = False
        point[index] = value

    def residual(values):
        point[free] = values
        background, signal, location, width = point
        z = (model.x - location) / width
        e = np.exp(-0.5 * z**2)
        r, d = deviance(model.y, background + signal * e)
        gradient = np.column_stack(
            (np.ones_like(z), e, signal * e * z / width, signal * e * z**2 / width)
        )
        return r, d[:, None] * gradient[:, free]

    result = least_squares(
        lambda v: residual(v)[0],
        point[free],
        jac=lambda v: residual(v)[1],
        x_scale="jac",
        bounds=(model.lower[free], model.upper[free]),
        ftol=3e-15,
        xtol=3e-15,
        gtol=3e-15,
        max_nfev=200,
    )
    if not result.success or result.optimality > 1e-5:
        raise RuntimeError(
            ("least-squares oracle failed", fixed, result.message, result.optimality)
        )
    return 2.0 * result.cost


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows")
    parser.add_argument("seeds", nargs="*", type=int, default=(0, 24, 243, 648, 1771))
    args = parser.parse_args()
    rows = read(args.rows)
    for seed in args.seeds:
        vertices = rows["poisson", seed, True][2]
        model = Profile("poisson", seed)
        base = minimize(model, {})
        direct = np.array(
            [(minimize(model, {0: x, 1: y}) - base) / TARGET for x, y in vertices]
        )
        main = np.array([model.gap({0: x, 1: y}) / TARGET for x, y in vertices])
        if len(vertices):
            print(
                seed,
                len(vertices),
                "largest level residual",
                float(np.max(np.abs(direct - 1.0))),
                "largest oracle difference",
                float(np.max(np.abs(main - direct))),
            )
