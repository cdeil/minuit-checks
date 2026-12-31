"""Score paired MIGRAD states against the known minima in machine_limit.cxx."""

import argparse
import csv
import math
from collections import Counter
from pathlib import Path

import numpy as np

MODES = (
    ("float-1e-7", 4),
    ("noise-1e-7", 4),
    ("float-1e-10", 4),
    ("exact-8.88e-16", 8),
    ("exact-8.88e-16", 10),
    ("exact-8.88e-16", 12),
    ("zero-0", 4),
)
GAP_LEVELS = (0.0002, 0.002, 0.01, 0.045, 0.1)


def unpack(line, n):
    fields = line.split()
    position = np.empty(n)
    cov = np.empty((n, n))
    with_covariance = len(fields) == 8 + 2 * n + n * (n + 1) // 2
    k = 8
    for i in range(n):
        position[i] = float.fromhex(fields[k])
        k += 2
        if with_covariance:
            for j in range(i + 1):
                cov[i, j] = cov[j, i] = float.fromhex(fields[k])
                k += 1
    if k != len(fields):
        raise ValueError(f"Malformed hexadecimal state for fit {fields[0]}")
    return (
        position,
        cov if with_covariance else None,
        int(fields[6]),
        float.fromhex(fields[5]),
    )


def objective(kind, parameters, position):
    """Return the offset-free function, gradient and Hessian in external coordinates."""
    a, center, b = parameters.T
    x = position - center
    f = float(a @ (x * x))
    g = 2 * a * x
    h = np.diag(2 * a)
    if kind == 1:
        q = float(np.float32(0.1)) * a
        f += q @ (x**4)
        g += 4 * q * (x**3)
        h += np.diag(12 * q * x * x)
    for i in range(len(x) - 1):
        j = i + 1
        if kind == 2:
            weight = 10 * b[i]
            residual = x[j] - x[i] * x[i]
            f += weight * residual * residual
            g[i] -= 4 * weight * x[i] * residual
            g[j] += 2 * weight * residual
            h[i, i] += weight * (8 * x[i] * x[i] - 4 * residual)
            h[j, j] += 2 * weight
            h[i, j] = h[j, i] = -4 * weight * x[i]
        else:
            f += b[i] * x[i] * x[j]
            g[i] += b[i] * x[j]
            g[j] += b[i] * x[i]
            h[i, j] = h[j, i] = b[i]
    return f, g, h


def relative_variances(cov, hessian):
    if cov is None or min(np.linalg.eigvalsh(hessian)) <= 0:
        return float("nan"), float("nan")
    lower = np.linalg.cholesky(hessian)
    variances = np.linalg.eigvalsh(lower.T @ cov @ lower / 2)
    return variances[0], variances[-1]


def check_gap(recomputed, row):
    printed = float(row["above_min"])
    if not np.isclose(recomputed, printed, rtol=5.1e-6, atol=5e-14):
        raise ValueError(
            f"The archive and geometry builds disagree at fit {row['fit']}"
        )


def run_shard(old, new, ref, geometry, expected_fits):
    gains = []
    valid_unchanged = changed = 0
    with (
        old.open() as old_table,
        new.open() as new_table,
        ref.open() as ref_table,
        old.with_suffix(".states").open() as old_states,
        new.with_suffix(".states").open() as new_states,
        ref.with_suffix(".states").open() as ref_states,
        geometry.open() as shapes,
    ):
        tables = [
            csv.DictReader(file, delimiter="\t")
            for file in (old_table, new_table, ref_table)
        ]
        rows = zip(*tables, old_states, new_states, ref_states, shapes, strict=True)
        n_rows = 0
        for a, b, z, s0, s1, sz, shape in rows:
            n_rows += 1
            fields = shape.split()
            if fields[:3] != [a["fit"], a["kind"], a["npar"]] or not (
                a["fit"]
                == b["fit"]
                == z["fit"]
                == s0.split()[0]
                == s1.split()[0]
                == sz.split()[0]
            ):
                raise ValueError(f"Unpaired rows in {old} at sample {n_rows}")
            if a["valid"] == "1":
                if a != b or s0 != s1:
                    raise ValueError(
                        f"Previously valid row changed in {old} at fit {a['fit']}"
                    )
                valid_unchanged += 1
            if s0 != s1:
                changed += 1
            if a["valid"] == "1" or b["valid"] == "0":
                continue

            kind, n = int(a["kind"]), int(a["npar"])
            params = np.array([float.fromhex(value) for value in fields[4:]]).reshape(
                (n, 3)
            )
            center = params[:, 1]
            x, cov, cov_status, reported_edm = unpack(s1, n)
            old_x, _, _, _ = unpack(s0, n)
            zero_x, _, _, _ = unpack(sz, n)
            gap, gradient, hessian = objective(kind, params, x)
            old_gap = objective(kind, params, old_x)[0]
            zero_gap = objective(kind, params, zero_x)[0]
            for model_gap, row in ((gap, b), (old_gap, a), (zero_gap, z)):
                check_gap(model_gap, row)
            center_hessian = objective(kind, params, center)[2]
            delta = x - center
            true_cov = 2 * np.linalg.inv(center_hessian)
            radius = np.sqrt(delta @ center_hessian @ delta / 2)
            marginal = max(abs(delta) / np.sqrt(np.diag(true_cov)))
            local_low, local_high = relative_variances(cov, hessian)
            center_low, _ = relative_variances(cov, center_hessian)
            analytic_edm = float("nan")
            if min(np.linalg.eigvalsh(hessian)) > 0:
                analytic_edm = gradient @ np.linalg.solve(hessian, gradient) / 2

            endpoint_miss = error_miss = float("nan")
            if b["minos"] == "1" and z["minos"] == "1":
                errors = [float(b[side]) for side in ("lower", "upper")]
                reference = [float(z[side]) for side in ("lower", "upper")]
                endpoint_miss = max(
                    abs((x[0] + e) - (zero_x[0] + ref_e)) / abs(ref_e)
                    for e, ref_e in zip(errors, reference)
                )
                error_miss = max(
                    abs(e - ref_e) / abs(ref_e) for e, ref_e in zip(errors, reference)
                )
            gains.append(
                {
                    "file": new.name,
                    "fit": a["fit"],
                    "offset": float.fromhex(fields[3]),
                    "gap": float(gap),
                    "old_gap": float(old_gap),
                    "zero_gap": float(zero_gap),
                    "radius": float(radius),
                    "marginal": float(marginal),
                    "edm": reported_edm,
                    "analytic_edm": float(analytic_edm),
                    "cov_status": cov_status,
                    "local_low": float(local_low),
                    "local_high": float(local_high),
                    "center_low": float(center_low),
                    "pull": float(b["pull"]),
                    "endpoint_miss": float(endpoint_miss),
                    "error_miss": error_miss,
                    "moved": not np.array_equal(old_x, x),
                }
            )
        if n_rows != expected_fits:
            raise ValueError(
                f"Expected {expected_fits} paired rows in {old}, found {n_rows}"
            )
    return gains, valid_unchanged, changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "archive",
        type=Path,
        help="directory containing the archived .tsv and .states files",
    )
    parser.add_argument(
        "geometry",
        type=Path,
        help="output directory from run.sh, from the same C++ standard library",
    )
    parser.add_argument("--baseline", default="base")
    parser.add_argument("--topic", default="outer-machine-limit")
    parser.add_argument("--fits", type=int, default=12000)
    parser.add_argument(
        "--rows", type=Path, help="optional output TSV of individual gains"
    )
    args = parser.parse_args()

    gains = []
    unchanged = changed = 0
    print(
        "condition\tadded\tgap>0.0002\tgap>0.002\tgap>0.01\tgap>0.045\tgap>0.1\tmin variance ratio<0.5\tmax gap"
    )
    for mode, power in MODES:
        group = []
        for strategy in range(3):
            shard = f"{mode}-{power}-{strategy}-follow.tsv"
            ref = args.archive / f"{args.baseline}-zero-0-4-{strategy}-follow.tsv"
            results, same, different = run_shard(
                args.archive / f"{args.baseline}-{shard}",
                args.archive / f"{args.topic}-{shard}",
                ref,
                args.geometry / f"geometry-{power}.txt",
                args.fits,
            )
            group.extend(results)
            unchanged += same
            changed += different
        counts = [sum(row["gap"] > level for row in group) for level in GAP_LEVELS]
        cov_misses = sum(row["local_low"] < 0.5 for row in group)
        print(
            f"{mode}-{power}",
            len(group),
            *counts,
            cov_misses,
            max((row["gap"] for row in group), default=0),
            sep="\t",
        )
        gains.extend(group)

    print(
        f"\nUnchanged baseline-valid states: {unchanged}, changed states: {changed}, gains: {len(gains)}"
    )
    if not gains:
        return
    print("Covariance status counts", Counter(row["cov_status"] for row in gains))
    classification = Counter(
        (
            row["gap"] > 0.002,
            not math.isfinite(row["local_low"])
            or row["local_low"] < 0.5
            or row["local_high"] > 2.0,
        )
        for row in gains
    )
    print(
        "Counts by (gap exceeds 0.002, variance exceeds factor of two)", classification
    )
    print(
        "Gains that moved and improved",
        sum(row["moved"] and row["gap"] < row["old_gap"] for row in gains),
    )
    print(
        "Gap above nominal / final / other thresholds",
        [sum(row["gap"] > level for row in gains) for level in GAP_LEVELS],
    )
    print(
        "Local variance ratio below 0.5, 0.1 and 0.01",
        [sum(row["local_low"] < level for row in gains) for level in (0.5, 0.1, 0.01)],
    )
    print(
        "Endpoint and error-length shifts >10%",
        [
            sum(row[field] > 0.1 for row in gains)
            for field in ("endpoint_miss", "error_miss")
        ],
    )
    for field in (
        "gap",
        "zero_gap",
        "radius",
        "marginal",
        "pull",
        "endpoint_miss",
        "error_miss",
    ):
        row = max(
            (row for row in gains if np.isfinite(row[field])),
            key=lambda row: row[field],
            default=None,
        )
        if row:
            print(f"Largest {field}", row[field], row["file"], row["fit"])
    row = min(
        gains,
        key=lambda row: (
            row["local_low"] if np.isfinite(row["local_low"]) else float("inf")
        ),
    )
    print("Smallest local variance ratio", row["local_low"], row["file"], row["fit"])
    if args.rows:
        with args.rows.open("w") as output:
            writer = csv.DictWriter(output, fieldnames=list(gains[0]), delimiter="\t")
            writer.writeheader()
            writer.writerows(gains)


if __name__ == "__main__":
    main()
