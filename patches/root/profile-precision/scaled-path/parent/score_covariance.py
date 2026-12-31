"""Check adopted HESSE covariance and EDM against model derivatives in double."""

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.append(os.environ["MINUIT_SCALED_PATH"])
from likeness import Profile


def derivatives(oracle, p):
    if oracle.kind == "gauss":
        center, width = oracle.center
        m, s = p
        d = m - center
        rc = (width**2 + d**2) / s**2
        n = oracle.count
        gradient = np.array([n * d / s**2, n * (1 - rc) / s])
        hessian = np.array(
            [
                [n / s**2, -2 * n * d / s**3],
                [-2 * n * d / s**3, n * (3 * rc - 1) / s**2],
            ]
        )
        return gradient, hessian
    _, gradient, hessian = oracle.cost(p)
    if oracle.kind == "expdecay":
        columns = []
        for i in range(len(p)):
            move = np.zeros(len(p))
            move[i] = 4e-6 * max(1.0, abs(p[i]))
            columns.append(
                (oracle.cost(p + move)[1] - oracle.cost(p - move)[1]) / (2 * move[i])
            )
        hessian = np.column_stack(columns)
        hessian = (hessian + hessian.T) / 2
    return gradient, hessian


def measure(oracle, point, cov):
    gradient, hessian = derivatives(oracle, point)
    precision = np.linalg.cholesky(hessian / (2 * oracle.up))
    relative = precision.T @ cov @ precision
    eigen = np.linalg.eigvalsh(relative)
    return 0.5 * gradient @ np.linalg.solve(hessian, gradient) / oracle.up, max(
        abs(eigen - 1)
    )


def score(file):
    metrics = defaultdict(Counter)
    maxima = defaultdict(dict)
    for row in map(json.loads, file):
        kind, seed = row[:2]
        _, reason, before, _extra, _, after, _intermediate, _model = row[-1]
        if reason != "adopted":
            continue
        oracle = Profile(kind, seed)
        n = len(oracle.center)
        e0, c0 = measure(oracle, np.asarray(before[4]), np.reshape(before[5], (n, n)))
        e1, c1 = measure(oracle, np.asarray(after[4]), np.reshape(after[5], (n, n)))
        stats = metrics[kind]
        stats["adopted"] += 1
        stats["true EDM improved"] += e1 < e0
        stats["true EDM worsened"] += e1 > e0
        stats["new true EDM/Up > 0.001"] += e1 > 0.001
        stats["covariance relative eigen error improved"] += c1 < c0
        stats["new covariance relative eigen error > 3%"] += c1 > 0.03
        for key, value in (
            ("before true EDM/Up", e0),
            ("after true EDM/Up", e1),
            ("before relative eig error", c0),
            ("after relative eig error", c1),
        ):
            if key not in maxima[kind] or value > maxima[kind][key][0]:
                maxima[kind][key] = (float(value), seed)
    return {
        "metrics": {k: {m: int(x) for m, x in v.items()} for k, v in metrics.items()},
        "maxima": maxima,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows")
    args = parser.parse_args()
    with open(args.rows) as file:
        print(json.dumps(score(file), indent=2))


if __name__ == "__main__":
    main()
