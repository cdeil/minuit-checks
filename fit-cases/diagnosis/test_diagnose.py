"""Small deterministic tests for targets, discrimination, and evaluation accounting."""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from benchmark import (
    CASES,
    case_module,
    chi2_reset,
    contour_score,
    evaluate,
    pack,
    planted_fix,
    planted_quadratic,
    tight_hesse,
    unchanged,
)
from challenge import Answer, Exhausted, Task
from oracle import reference


class DiagnosisTests(TestCase):
    def test_baselines_and_valid_status(self):
        for name, case in CASES.items():
            with self.subTest(case=name):
                original = evaluate(name, case, unchanged)
                hesse = evaluate(name, case, tight_hesse)
                correct = evaluate(name, case, planted_fix)
                analytic = evaluate(name, case, planted_quadratic)
                self.assertTrue(original["score"]["valid"])
                self.assertTrue(original["score"]["accurate_covariance_flag"])
                self.assertEqual(original["success"], case.cause == "clean")
                self.assertEqual(
                    original["audit"]["pass_workflow"], case.cause == "clean"
                )
                self.assertEqual(hesse["success"], case.cause == "clean")
                self.assertTrue(correct["success"], correct)
                self.assertTrue(analytic["success"], analytic)
                self.assertLessEqual(correct["charged"], case.config["budget"])

    def test_correct_diagnosis_without_fixing_bad_gradient_is_incomplete(self):
        name = "fit_31"

        def diagnose_only(task):
            return Answer(
                ("gradient",),
                "The supplied slope derivative has the wrong sign.",
                task.original,
            )

        score = evaluate(name, CASES[name], diagnose_only)
        self.assertTrue(score["score"]["numeric"])
        self.assertTrue(score["diagnosis"])
        self.assertFalse(score["audit"]["consistent_gradient"])
        self.assertFalse(score["success"])

    def test_clean_conditional_request_is_a_control(self):
        name = "fit_92"
        comparison = evaluate(name, CASES[name], chi2_reset)
        self.assertTrue(comparison["false_positive"])
        self.assertTrue(comparison["clean_edit"])
        self.assertFalse(comparison["score"]["pass_region"])
        self.assertTrue(comparison["original_score"]["pass_region"])

    def test_gaussian_reference_profiles_against_constrained_normal_equations(self):
        for name in ("fit_17", "fit_13", "fit_92"):
            case = CASES[name]
            target = reference(case)
            data = case.data
            t = np.asarray(data["position"])
            y = np.asarray(data["reading"])
            design = np.array([np.ones_like(t), t, t**2]).T
            index = np.arange(len(t))
            cov = np.outer(data["sigma"], data["sigma"]) * data["rho"] ** abs(
                np.subtract.outer(index, index)
            )
            precision = np.linalg.inv(cov)
            if target.endpoints is None:
                normal = np.linalg.cholesky(
                    target.covariance[np.ix_(target.interest, target.interest)]
                )
                centre = target.values[list(target.interest)]
                queries = [
                    centre + np.sqrt(target.threshold) * normal[:, i] for i in range(2)
                ]
            else:
                queries = [[point] for point in target.endpoints]
            project = target.interest
            fixed = (
                tuple(case.config["fixed"])
                + project
                + tuple(
                    case.config["parameters"].index(n)
                    for n in case.config["requested_freeze"]
                )
            )
            nuisance = [i for i in range(len(target.values)) if i not in fixed]
            for query in queries:
                x = target.values.copy()
                x[list(project)] = query
                a = design[:, nuisance]
                y_cond = y - design[:, list(fixed)] @ x[list(fixed)]
                x[nuisance] = np.linalg.solve(
                    a.T @ precision @ a, a.T @ precision @ y_cond
                )
                self.assertAlmostEqual(
                    target.objective(x) - target.objective(target.values),
                    target.threshold,
                    places=10,
                )

    def test_shape_reference_against_direct_integrals_and_central_difference(self):
        for name in ("fit_54", "fit_71"):
            case = CASES[name]
            target = reference(case)
            a, b = (
                np.asarray(case.data["edges"][:-1]),
                np.asarray(case.data["edges"][1:]),
            )
            counts = np.asarray(case.data["counts"])

            def direct(beta, a=a, b=b, counts=counts):
                # Integrate each affine bin by the trapezoid rule.
                integral = (b - a) * ((1 + beta * a) + (1 + beta * b)) / 2
                return float(-2 * counts @ np.log(integral / integral.sum()))

            (best,) = target.values
            derivative = (direct(best + 1e-5) - direct(best - 1e-5)) / 2e-5
            self.assertAlmostEqual(derivative, 0, places=5)
            for x in target.endpoints:
                self.assertAlmostEqual(
                    direct(x) - direct(best), target.threshold, places=10
                )

    def test_contour_with_right_rise_and_missing_angular_coverage_fails(self):
        target = reference(CASES["fit_13"])
        covariance = target.covariance[np.ix_(target.interest, target.interest)]
        angle = np.linspace(0, 0.25, 16)
        coords = np.array([np.cos(angle), np.sin(angle)])
        centre = target.values[list(target.interest)]
        ring = (
            centre
            + np.sqrt(target.threshold) * (np.linalg.cholesky(covariance) @ coords).T
        )
        score = contour_score(ring, target, required=16)
        self.assertEqual(score["distinct"], 16)
        self.assertAlmostEqual(score["rise_error"], 0, places=10)
        self.assertGreater(score["max_angular_gap"], np.pi / 2)
        self.assertFalse(score["pass_region"])

    def test_model_rejects_moved_constant_and_out_of_bounds_input(self):
        fixed_task = Task(case_module("fit_17", CASES["fit_17"]))
        with self.assertRaisesRegex(ValueError, "exact constant"):
            fixed_task.model([1, 0.6, -0.17001])
        self.assertEqual(fixed_task.meter.spent, 0)
        self.assertEqual(fixed_task.meter.tallies["checks"]["changed_constant"], 1)
        bounded_task = Task(case_module("fit_54", CASES["fit_54"]))
        with self.assertRaisesRegex(ValueError, "limits"):
            bounded_task.model([-0.181])
        self.assertEqual(bounded_task.meter.spent, 0)
        self.assertEqual(bounded_task.meter.tallies["checks"]["outside_domain"], 1)

    def test_meter_counts_callbacks_and_guards_model_invocations(self):
        name = "fit_17"
        task = Task(case_module(name, CASES[name]))
        fit = task.reproduce()
        calls = sum(task.meter.tallies.values(), Counter())
        self.assertEqual(fit.native, (calls["fcn"], calls["gradient"]))
        self.assertEqual(calls["model"], calls["fcn"] + calls["gradient"])
        self.assertEqual(calls["jacobian"], calls["gradient"])
        start = task.configuration["start"]
        task.meter.budget = task.meter.spent + 1
        task.cost(start)
        with self.assertRaises(Exhausted):
            task.cost(start)
        self.assertEqual(task.meter.spent, task.meter.budget)
        self.assertEqual(
            task.meter.tallies["checks"], Counter(fcn=2, model=1, denied=1)
        )

    def test_interrupted_retry_stays_within_budget_and_keeps_reproduction(self):
        name = "fit_17"
        case = CASES[name]
        initial = evaluate(name, case, unchanged)
        budget = initial["charged"] + 2
        interrupted = evaluate(name, case, tight_hesse, budget=budget)
        self.assertEqual(interrupted["charged"], budget)
        self.assertEqual(interrupted["counts"]["denied"], 1)
        self.assertIn("Exhausted", interrupted["failure"])
        self.assertTrue(interrupted["score"]["numeric"])
        self.assertFalse(interrupted["success"])

    def test_public_pack_contains_no_held_out_material_or_oracle(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            output = Path(tmp)
            pack(output, split="open")
            allowed = {"TASK.md", "challenge.py"} | {
                n + ".py" for n, c in CASES.items() if c.split == "open"
            }
            self.assertEqual({p.name for p in output.iterdir()}, allowed)
            with self.assertRaises(ValueError):
                pack(output, split="holdout")
