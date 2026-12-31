"""Check native MINOS crossings by independently reoptimizing the nuisance parameters."""

import argparse
import json
from pathlib import Path

import numpy as np
from run import (
    WORK,
    Calls,
    clean,
    migrad,
    native_solver,
    nist,
    nist_cases,
    nist_jacobian,
)
from scipy.optimize import brentq, least_squares

PROFILES = {"DanWood": 1, "Rat43": 3}
METHODS = ("rust", "fumili", "migrad-numeric", "migrad-analytic")


def profile(case, entry, jacobian, parameter):
    centre = np.asarray(entry["solution"])
    other = np.arange(len(centre)) != parameter
    up = entry["rss"] / (len(entry["rows"]) - len(centre))

    def cost(fixed):
        def expand(free):
            x = centre.copy()
            x[parameter] = fixed
            x[other] = free
            return x

        fit = least_squares(
            lambda free: case.residual(expand(free)),
            centre[other],
            jac=lambda free: jacobian(expand(free))[:, other],
            method="trf",
            ftol=1e-13,
            gtol=1e-13,
            xtol=1e-13,
            max_nfev=10_000,
        )
        if not fit.success:
            raise RuntimeError(
                f"Nuisance fit failed at {case.name} {fixed}: {fit.message}"
            )
        return 2 * fit.cost

    def crossing(p):
        return (cost(p) - case.target) / up - 1

    def root(direction):
        start = centre[parameter]
        for width in (0.5, 1, 2, 4):
            edge = start + direction * width * entry["sd"][parameter]
            if crossing(edge) > 0:
                return brentq(crossing, *sorted((start, edge)))
        raise RuntimeError(f"No crossing in bracket: {case.name}, {direction}")

    return up, [root(-1), root(1)], cost


def rows(directory):
    native = {method: native_solver(method, directory) for method in ("rust", "fumili")}
    entries = json.loads(nist.FIXTURE.read_text())
    for case in nist_cases():
        name = case.name.split("/")[1]
        if name not in PROFILES:
            continue
        entry = entries[name]
        jacobian = nist_jacobian(name, entry)
        parameter = PROFILES[name]
        up, reference, cost = profile(case, entry, jacobian, parameter)
        for method in METHODS:
            calls = Calls(case.residual, jacobian)
            if method in native:
                result = native[method](
                    case, len(entry["rows"]), calls, (parameter, up)
                )
            else:
                result = migrad(
                    case, calls, method.endswith("-analytic"), (parameter, up)
                )
            reached = case.reached(result["x"], case.f(result["x"]))
            row = {
                "case": case.name,
                "method": method,
                "parameter": parameter + 1,
                "reference": reference,
                "up": up,
                "fit_valid": result["valid"],
                "reached": bool(reached),
            }
            if reached and "profile" in result:
                outcome = result["profile"]
                endpoints = result["x"][parameter] + np.asarray(outcome["offsets"])
                # Measure the reported crossing relative to that fit's score.
                baseline = case.f(result["x"])
                levels = [
                    (cost(x) - baseline) / up if valid else None
                    for x, valid in zip(endpoints, outcome["valid"], strict=True)
                ]
                row.update(outcome, endpoints=endpoints, independent_levels=levels)
            yield clean(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-dir", type=Path, default=WORK)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.output.open("w") as out, np.errstate(all="ignore"):
        for row in rows(args.native_dir):
            print(json.dumps(row, allow_nan=False, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
