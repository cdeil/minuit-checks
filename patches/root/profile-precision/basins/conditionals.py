"""Score the conditional fit traces, and test a derivative-based correction."""

import argparse
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
from check_levels import conditional
from poisson import observations, poisson

NAMES = ("b", "s", "mu", "sig")


def trace(path):
    groups = {}
    for line in path.read_text().splitlines():
        kind, *items = line.split()
        if kind == "SEED":
            seed = int(items[0])
        elif kind == "CROSS":
            p, direction, aim = items
            row = groups[seed, int(p), int(direction)] = {"aim": float(aim), "fits": []}
        elif kind == "FIT":
            stage, valid, above, limit, cov, calls, value, edm, *point = items
            row["fits"].append(
                {
                    "stage": stage,
                    "valid": int(valid),
                    "above": int(above),
                    "limit": int(limit),
                    "cov": int(cov),
                    "calls": int(calls),
                    "value": float(value),
                    "edm": float(edm),
                    "point": np.array(point, dtype=float),
                }
            )
        elif kind == "EXIT":
            row["exit"] = items[0]
        elif kind == "VALUE":
            row[items[0]] = float(items[1])
    return groups


def poisson_derivatives(seed):
    data = observations(seed)
    k = np.arange(data.size)

    def evaluate(point):
        b, s, mu, sigma = point
        z = (k - mu) / sigma
        t = np.exp(-0.5 * z**2)
        shape = np.array([np.ones_like(t), t, s * t * z / sigma, s * t * z**2 / sigma])
        expected = b + s * t
        factor = 1 - data / expected
        grad = shape @ factor
        hess = (shape * (data / expected**2)) @ shape.T
        hess[1, 2] += factor @ (t * z / sigma)
        hess[1, 3] += factor @ (t * z**2 / sigma)
        hess[2, 1] = hess[1, 2]
        hess[3, 1] = hess[1, 3]
        hess[2, 2] += factor @ (s * t * (z * z - 1) / sigma**2)
        hess[2, 3] += factor @ (s * t * (z**3 - 2 * z) / sigma**2)
        hess[3, 2] = hess[2, 3]
        hess[3, 3] += factor @ (s * t * (z**4 - 3 * z**2) / sigma**2)
        return grad, hess

    return evaluate


def branch_correct(seed, index, stop, errors, aim):
    """Use a conditional minimum promised inside a strongly convex region.

    The curvature bound and FCN error margin are explicit experiment inputs.
    The Hessian at the current point is used to calculate the next step, while
    the promised lower curvature bound is used to evaluate the stopping rule.
    """
    f = poisson(seed)
    deriv = poisson_derivatives(seed)
    mask = np.arange(4) != index
    scale = errors[mask]
    lower_curvature = 0.1
    fcn_error = 8e-4
    calls = Counter()
    spectra = []

    def conditional(point):
        point = point.copy()
        for _ in range(4):
            grad, hess = deriv(point)
            calls["derivatives"] += 1
            jac = scale * grad[mask]
            scaled = scale[:, None] * hess[np.ix_(mask, mask)] * scale
            spectrum = np.linalg.eigvalsh(scaled)
            if spectrum[0] < lower_curvature:
                raise ValueError(f"Curvature too small at {point}")
            spectra.append(spectrum[0])
            gap = jac @ jac / (2 * lower_curvature)
            if gap <= 1e-5:
                calls["values"] += 1
                return f(*point), gap, grad[index], point
            point[mask] -= scale * np.linalg.solve(scaled, jac)
        raise ValueError(f"Correction did not converge at {point}")

    level, _, slope, point = conditional(stop)
    if abs(slope * errors[index]) < 0.1:
        raise ValueError("Flat profile")
    point[index] -= (level - aim) / slope
    level, _, _, point = conditional(point)
    direction = np.sign(slope)
    step = 0.03 * errors[index]
    ends = []
    for signed_step in (-direction * step, direction * step):
        shifted = point.copy()
        shifted[index] += signed_step
        ends.append(conditional(shifted))
    inside, outside = ends
    bracket = inside[0] + 2 * fcn_error < aim < outside[0] - outside[1] - 2 * fcn_error
    return bracket, point[index], calls, min(spectra), level - aim


def analyze(directory):
    oracle = lru_cache(None)(conditional)
    for variant in ("guarded", "two-starts"):
        groups = trace(directory / variant / "run.trace")
        results = dict(map(json.loads, (directory / variant / "run.jsonl").open()))
        failed = Counter()
        ranks = Counter()
        for seed, result in results.items():
            true_fcn = poisson(seed, np.float64)
            deriv = poisson_derivatives(seed)
            for i, d, valid, _, _, _, _, new in result["sides"]:
                row = groups[seed, i, d]
                first = next((f for f in row["fits"] if f["stage"] == "retry"), None)
                second = next((f for f in row["fits"] if f["stage"] == "second"), None)
                if first and second and first["valid"] and second["valid"]:
                    raw_rank = np.sign(first["value"] - second["value"])
                    exact_difference = true_fcn(*first["point"]) - true_fcn(
                        *second["point"]
                    )
                    if abs(exact_difference) > 1e-10:
                        ranks["both_valid_distinct_F64"] += 1
                        ranks["opposite_order"] += int(raw_rank * exact_difference < 0)
                        ranks["raw_tie"] += int(raw_rank == 0)
                        ranks["tie_chooses_higher_F64"] += int(
                            raw_rank == 0 and exact_difference > 0
                        )
                if valid:
                    continue
                if new:
                    failed["new-parent"] += 1
                    continue
                stage = row["exit"]
                terminal_name = (
                    "verify" if stage in ("endpoint-refit", "cov-ratio") else "path"
                )
                fit = [f for f in row["fits"] if f["stage"] == terminal_name][-1]
                point = fit["point"]
                grad, hess = deriv(point)
                mask = np.arange(4) != i
                g = grad[mask]
                print(
                    f"{variant} seed={seed} {NAMES[i]} {d:+d} gate={stage} x={point[i]:.12g} "
                    f"raw_minus_aim={fit['value'] - row['aim']:+.8g} EDM={fit['edm']:.8g} "
                    f"quadratic_gap={g @ np.linalg.solve(hess[np.ix_(mask, mask)], g) / 2:.8g} "
                    f"raw_noise={fit['value'] - true_fcn(*point):+.8g}"
                )
                passed, x, calls, eigmin, level = branch_correct(
                    seed, i, point, np.array(result["errors"]), row["aim"]
                )
                check = oracle("poisson", seed)
                error = check(NAMES[i], x) - 1
                edge = d * 0.03 * result["errors"][i]
                exact_bracket = (
                    check(NAMES[i], x - edge) < 1 < check(NAMES[i], x + edge)
                )
                failed[stage] += 1
                failed["correction_bracketed"] += int(passed)
                failed["oracle_bracketed"] += int(exact_bracket)
                failed["correction_values"] += calls["values"]
                failed["correction_derivatives"] += calls["derivatives"]
                print(
                    f"  conditional correction bracketed={passed} x={x:.12g} {dict(calls)} "
                    f"min_sampled_scaled_curvature={eigmin:.6f} raw_minus_aim={level:+.8g} "
                    f"independent_level_error={error:+.8g} independent_bracketed={exact_bracket}"
                )
        print(variant, "failure counts and correction costs", dict(failed))
        print(variant, "first vs second refined starts", dict(ranks))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    args = cli.parse_args()
    analyze(args.directory)
