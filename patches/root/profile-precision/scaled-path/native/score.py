"""Check callback counts, paired coverage, and independently profiled accuracy."""

import argparse
import json
import math
from collections import Counter

import numpy as np
from audit_profiles import LEVEL, Oracle, load
from likeness import Profile
from replay import KINDS, source
from score_covariance import measure


def score(path, holdout, full_roots, fast_profile, coverage):
    candidate = load(path)
    directory = source / "holdout" if holdout else source
    base = load(directory / "scores/likelihood-base.jsonl")
    if coverage:
        prior = load(coverage)
    elif holdout:
        prior = load(directory / "parent/model-calibrated-checked.jsonl")
    else:
        prior = load(source / "parent/none-checked.jsonl")
    stats = {kind: Counter() for kind in KINDS}
    maxima = {kind: {} for kind in KINDS}
    migration = {kind: {} for kind in KINDS}
    for (kind, seed, single), record in candidate.items():
        assert single
        parent, profiles, contour, contour_counts, *details = record
        old = prior[kind, seed, True]
        double = base[kind, seed, False]
        out = stats[kind]
        out["valid parents"] += parent[0]
        if bool(parent[0]) != bool(old[0][0]):
            direction = "valid parents gained" if parent[0] else "valid parents lost"
            migration[kind].setdefault(direction, []).append(seed)
            out[direction] += 1
        counts = {
            "parent": [parent[-1]],
            "MINOS": [item[-1] for item in profiles],
            "contour": [contour_counts],
        }
        for stage, callbacks in counts.items():
            for actual, gradient, nonfinite, gradient_nonfinite, reported in callbacks:
                out[stage + " FCN"] += actual
                out[stage + " call mismatches"] += actual != reported
                out[stage + " nonfinite inputs"] += nonfinite
                assert not gradient and not gradient_nonfinite
        old_sides = {
            (i, j) for i, *sides, _ in old[1] for j, side in enumerate(sides) if side[0]
        }
        new_sides = {
            (i, j)
            for i, *sides, _ in profiles
            for j, side in enumerate(sides)
            if side[0]
        }
        out["sides"] += len(new_sides)
        out["sides gained"] += len(new_sides - old_sides)
        out["sides lost"] += len(old_sides - new_sides)
        out["intervals"] += sum(bool(lo[0] and hi[0]) for i, lo, hi, _ in profiles)
        complete = len(contour) == 8
        out["complete contours"] += complete
        out["complete contours gained"] += complete and len(old[2]) != 8
        out["complete contours lost"] += not complete and len(old[2]) == 8
        if not parent[0]:
            continue

        def error(label, value, *suffix, kind=kind, seed=seed, out=out):
            assert math.isfinite(value), (kind, seed, label, value)
            out[label + " >3%"] += bool(value > 0.03)
            candidate = (float(value), seed, *suffix)
            if candidate > maxima[kind].get(label, (0.0, -1)):
                maxima[kind][label] = candidate

        oracle = Profile(kind, seed) if fast_profile else Oracle(kind, seed)
        if details and len(details[0]) == 4:
            cov_flat, precision, forced, reached = details[0]
            assert precision == 1e-7 and not reached
            n = len(parent[4])
            out["status 3"] += parent[1] == 3
            out["forced covariance"] += forced
            if cov_flat:
                exact_gradient = oracle if fast_profile else Profile(kind, seed)
                cov = np.asarray(cov_flat).reshape((n, n))
                edm, rel_cov = measure(exact_gradient, np.asarray(parent[4]), cov)
                error("covariance relative eigenvalue", rel_cov)
                error("independent EDM/Up", edm)
        for i, lo, hi, _ in profiles:
            for j, side in enumerate((lo, hi)):
                if not side[0]:
                    continue
                sign = 2 * j - 1
                coordinate = side[2]
                displacement = coordinate - parent[4][i]
                assert sign * displacement > 0
                error("profile level", abs(oracle.gap({i: coordinate}) - 1), i, sign)
                if double[0][0] and double[1][i][j + 1][0]:
                    reference = double[1][i][j + 1][2] - double[0][4][i]
                    error(
                        "signed relative to paired double",
                        abs(displacement / reference - 1),
                        i,
                        sign,
                    )
                else:
                    out["missing paired double sides"] += 1
                if full_roots:
                    root = oracle.root(i, sign, coordinate) - oracle.center[i]
                    error(
                        "endpoint independent",
                        abs((coordinate - oracle.center[i]) / root - 1),
                        i,
                        sign,
                    )
                    error("signed independent", abs(displacement / root - 1), i, sign)
                else:
                    for label, width in (
                        ("endpoint independent", coordinate - oracle.center[i]),
                        ("signed independent", displacement),
                    ):
                        inside = oracle.gap({i: oracle.center[i] + width / 1.03})
                        outside = oracle.gap({i: oracle.center[i] + width / 0.97})
                        out[label + " >3%"] += not (
                            width * sign > 0 and inside <= 1 <= outside
                        )
        if complete:
            rays = np.asarray(contour) - oracle.center[:2]
            following = np.roll(rays, -1, axis=0)
            angles = np.arctan2(
                rays[:, 0] * following[:, 1] - rays[:, 1] * following[:, 0],
                (rays * following).sum(axis=1),
            )
            out["bad contour winding"] += not (
                np.all(angles > 0) and abs(angles.sum() - 2 * math.pi) < 1e-10
            )
            for x, y in contour:
                error("contour level", abs(oracle.gap({0: x, 1: y}) / LEVEL - 1))
    return {"counts": stats, "worst": maxima, "status changes": migration}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows")
    parser.add_argument("--holdout", action="store_true")
    parser.add_argument("--coverage", help="Alternative paired coverage reference")
    parser.add_argument("--full-roots", action="store_true")
    parser.add_argument("--fast-profile", action="store_true")
    args = parser.parse_args()
    if args.fast_profile and args.full_roots:
        parser.error("--fast-profile brackets endpoints by level")
    print(
        json.dumps(
            score(
                args.rows,
                args.holdout,
                args.full_roots,
                args.fast_profile,
                args.coverage,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
