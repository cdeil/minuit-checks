"""Bounded least-squares comparison for the Limits page."""

import json

import scipy
from scipy import optimize

assert scipy.__version__ == "1.18.0"


def compare(start, upper, target):
    def run(method):
        calls = []

        def residual(p):
            calls.append(float(p[0]))
            return p[0] - target

        if method.startswith("trf"):
            options = {"ftol": None} if method == "trf-no-ftol" else {}
            result = optimize.least_squares(
                residual,
                [start],
                jac=lambda p: [[1.0]],
                bounds=(0, upper),
                method="trf",
                **options,
            )
            fval = 2 * result.cost
        else:
            result = optimize.minimize(
                lambda p: residual(p) ** 2,
                [start],
                method=method,
                jac=(lambda p: [2 * (p[0] - target)]) if method == "L-BFGS-B" else None,
                bounds=[(0, upper)],
            )
            fval = result.fun
        return {
            "first": calls[0],
            "x": float(result.x[0]),
            "fval": float(fval),
            "calls": len(calls),
            "valid": bool(result.success),
            "status": int(result.status),
        }

    return json.dumps(
        {m: run(m) for m in ("L-BFGS-B", "trf", "trf-no-ftol", "Nelder-Mead")}
    )
