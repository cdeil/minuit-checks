"""Recheck Gaussian fits by direct constrained solves and counts by quadrature."""

import json
import sys
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.stats import chi2

import oracle
from diagnosis_cases import CASES
from report import pairs


def independent(case):
    cfg = case.config
    data = case.data
    names = cfg["parameters"]
    active = tuple(names.index(name) for name in cfg["interest"])
    threshold = chi2.ppf(cfg["requested_confidence"], len(active))
    hold = tuple(names.index(name) for name in cfg["requested_freeze"])
    if case.family == "gaussian":
        x = np.asarray(data["position"])
        y = np.asarray(data["reading"])
        std = np.asarray(data["sigma"])
        rho = data["rho"]
        corr_precision = np.diag([1] + [1 + rho**2] * (len(x) - 2) + [1])
        corr_precision += np.diag([-rho] * (len(x) - 1), 1)
        corr_precision += np.diag([-rho] * (len(x) - 1), -1)
        weights = corr_precision / (1 - rho**2) / np.outer(std, std)
        designs = np.polynomial.polynomial.polyvander(x, 2)
        fixed = cfg["fixed"]

        def constrained(known, values):
            vary = tuple(i for i in range(len(names)) if i not in known)
            adjusted = y - designs[:, known] @ np.asarray(values)
            design = designs[:, vary]
            normal = design.T @ weights @ design
            fitted = np.empty(len(names))
            cov = np.zeros((len(names), len(names)))
            fitted[list(known)] = values
            fitted[list(vary)] = np.linalg.solve(normal, design.T @ weights @ adjusted)
            cov[np.ix_(vary, vary)] = np.linalg.inv(normal)
            return fitted, cov

        constants = tuple(cfg["start"][i] for i in fixed)
        center, covariance = constrained(fixed, constants)
        _, region_covariance = constrained(
            fixed + hold, constants + tuple(center[i] for i in hold)
        )

        def objective(theta):
            residual = designs @ theta - y
            return residual @ weights @ residual

        def rise(coords):
            fit, _ = constrained(
                fixed + hold + active,
                constants + tuple(center[i] for i in hold) + tuple(coords),
            )
            return objective(fit) - objective(center)

        if len(active) == 1:
            (index,) = active
            width = (threshold * region_covariance[index, index]) ** 0.5
            endpoints = center[index] + np.array([-width, width])
        else:
            endpoints = None
    else:
        lo, hi = cfg["limits"][0]
        edges = data["edges"]
        frequencies = np.asarray(data["counts"])
        widths = np.array([quad(lambda x: 1, a, b)[0] for a, b in pairwise(edges)])
        masses = np.array([quad(lambda x: x, a, b)[0] for a, b in pairwise(edges)])

        def raw(beta):
            return widths + beta * masses

        def probabilities(beta):
            weights = raw(beta)
            return weights / weights.sum()

        def derivative(beta):
            weights = raw(beta)
            return frequencies.sum() * masses.sum() / weights.sum() - frequencies @ (
                masses / weights
            )

        optimum = brentq(derivative, lo, hi, xtol=1e-14)
        center = np.array([optimum])
        weights = raw(optimum)
        information = (
            frequencies @ ((masses / weights) ** 2)
            - frequencies.sum() * (masses.sum() / weights.sum()) ** 2
        )
        covariance = np.array([[1 / information]])

        def rise(coords):
            return (
                -2
                * frequencies
                @ np.log(probabilities(coords[0]) / probabilities(optimum))
            )

        endpoints = np.array(
            [
                brentq(lambda p: rise([p]) - threshold, lo, optimum, xtol=1e-14),
                brentq(lambda p: rise([p]) - threshold, optimum, hi, xtol=1e-14),
            ]
        )
    return center, covariance, endpoints, active, threshold, rise


def compare(rows):
    if not __debug__:
        raise RuntimeError("Enable Python assertions for the independent checks.")
    list(pairs(rows))
    reference = {name: independent(case) for name, case in CASES.items()}
    for name, (center, cov, eps, interest, threshold, rise) in reference.items():
        expected = oracle.reference(CASES[name])
        assert np.allclose(center, expected.values, rtol=0, atol=1e-12), name
        assert np.allclose(cov, expected.covariance, rtol=0, atol=1e-12), name
        assert np.isclose(threshold, expected.threshold, rtol=0, atol=1e-12), name
        for delta in [0.01, 0.06, 0.17]:
            coords = center[list(interest)] + delta
            assert np.isclose(
                rise(coords), expected.profile_rise(coords), rtol=0, atol=1e-11
            ), name
        if eps is not None:
            assert np.allclose(eps, expected.endpoints, rtol=0, atol=1e-12), name

    phase_totals = defaultdict(Counter)
    largest = 0.0
    for row in rows:
        center, cov, eps, interest, threshold, rise = reference[row["case"]]
        fit = row["fit"]
        assert row["success"], row["session"]
        final_region = (
            fit["contour"] if eps is None else np.asarray(fit["endpoints"])[:, None]
        )
        error = max(abs(rise(coords) - threshold) for coords in final_region)
        largest = max(largest, error)
        assert abs(error - row["score"]["rise_error"]) < 1e-10
        assert error < 0.06
        for stage, counts in row["stages"].items():
            phase = (
                "original"
                if stage.startswith("reproduce")
                else "checks"
                if stage == "checks"
                else "refit"
            )
            phase_totals[row["policy"]][phase] += counts.get("model", 0) + counts.get(
                "jacobian", 0
            )
    print("Maximum absolute likelihood-ratio error", largest)
    for name in sorted(phase_totals):
        print(name, dict(phase_totals[name]))


if __name__ == "__main__":
    compare([json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()])
