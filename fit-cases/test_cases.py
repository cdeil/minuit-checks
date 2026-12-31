"""Checks of the problems and scorekeeper, independent of the recorded solver comparison."""

import dataclasses
import json

import numpy as np
import pytest
from numpy.polynomial import Polynomial
from scipy.optimize import root

import nist
from cases import Case, suite
from run import POLICIES, choose, run, starts

CASES = {c.name: c for c in suite()}


def test_nist():
    nist.verify()
    entries = json.loads(nist.FIXTURE.read_text())
    assert len(entries) == 27
    assert set(entries) == set(nist.NAMES)
    for name in entries:
        assert len(entries[name]["starts"]) == 2
        assert entries[name]["bytes"] > 0 and len(entries[name]["sha256"]) == 64


def test_instances():
    assert len(CASES) == len(list(suite()))
    assert {1, 2, 3, 10, 20, 100} <= {len(c.start) for c in CASES.values()}
    for c in CASES.values():
        x = np.array(c.start)
        assert len(x) == len(c.step) and np.all(np.asarray(c.step) > 0)
        assert c.bounds is None or len(c.bounds) == len(x)
        assert c.inside(x) and np.isfinite(c.f(x))
        assert c.f(x) == c.f(x)
        if c.solution is not None:
            sol = np.asarray(c.solution, dtype=float)
            assert c.reached(sol, c.f(sol)), c.name
        if c.residual is not None:
            r = c.residual(x)
            np.testing.assert_allclose(r @ r, c.f(x), rtol=1e-13)
        if c.name.startswith("minpack/broyden/"):
            sol = root(c.residual, c.start)
            assert sol.success and np.linalg.norm(c.residual(sol.x)) < 1e-6


def test_gradients():
    for c in CASES.values():
        if c.grad is None:
            continue
        x = np.array(c.start, dtype=float)
        for offset in (0.0, 0.4):
            p = x + offset * np.asarray(c.step)
            steps = 1.0e-4 * np.asarray(c.step)
            diff = np.array(
                [
                    (c.f(p + h) - c.f(p - h)) / (2 * step)
                    for h, step in zip(np.diag(steps), steps, strict=True)
                ]
            )
            g = c.grad(p)
            # Compare changes in the units of the original steps, including the 1e8 scale ratio.
            np.testing.assert_allclose(
                g * c.step, diff * c.step, rtol=2e-6, atol=2.0e-5, err_msg=c.name
            )


def test_tilted_himmelblau_oracle():
    # Solve both stationarity equations by eliminating y. With P=y²+2xy+A,
    # Q=2y³+(2x-13)y+B, reduce Q modulo P to D*y+E. Check all real roots.
    x = Polynomial([0.0, 1.0])
    a = 2 * x**3 - 21 * x - 7 + 0.05
    b = x**2 - 11 + 0.035
    d = 8 * x * x - 2 * a + 2 * x - 13
    e = 4 * x * a + b
    roots = (e * e - 2 * x * e * d + a * d * d).roots()
    case = CASES["tilted_himmelblau"]
    values = []
    for z in roots:
        if np.isreal(z) and abs(z.real) <= 5:
            u = z.real
            assert abs(d(u)) > 1.0e-7
            p = np.array([u, -e(u) / d(u)])
            if case.inside(p):
                np.testing.assert_allclose(case.grad(p), 0.0, atol=2e-6)
                values.append(case.f(p))
    assert len(values) == 9
    # On a vertical edge the first square is at least 9². On a horizontal
    # edge the second is at least 13². The tilt subtracts at most 0.85.
    np.testing.assert_allclose(min(values), case.target, atol=1e-12, rtol=1e-12)


def test_pairing_and_constraints():
    for c in CASES.values():
        offsets = list(starts(c, 71, 5))
        assert offsets[0] == c.start
        assert offsets == list(starts(c, 71, 5))
        assert all(c.inside(x) for x in offsets)
    domain = CASES["blocked_well"]
    assert not domain.inside([-2.0, 0.75, 0.4])
    assert not domain.inside([2.0, 0.75, 0.5])
    assert not domain.inside([np.nan, 0.75, 0.4])


@pytest.mark.parametrize("policy", POLICIES)
def test_budget(policy):
    c = CASES["units/10/42"]
    row = run(c, policy, budget=3)
    assert row["exhausted"]
    assert row["nfcn"] + row["ngrad"] == 3
    assert not row["success"]
    assert row["nfcn"] == sum(a["nfcn"] for a in row["attempts"])
    assert row["ngrad"] == sum(a["ngrad"] for a in row["attempts"])
    json.dumps(row, allow_nan=False)


def test_no_oracle_in_selection():
    c = CASES["well"]
    a = run(c, "starts")
    b = run(dataclasses.replace(c, target=1.0e8, solution=None), "starts")
    assert a["attempts"] == b["attempts"] and a["selected"] == b["selected"]
    assert not b["success"]
    assert (
        choose(
            [
                {"x": [2.0], "fval": 5.0, "valid": True},
                {"x": [3.0], "fval": 4.0, "valid": False},
            ]
        )
        == 0
    )
    assert choose([{"stopped": "budget", "valid": False}]) is None


def test_local_minimum_and_attempt_accounting():
    c = CASES["well"]
    local = run(c, "once")
    multi = run(c, "starts")
    assert local["valid"] and not local["reached"]
    assert multi["success"] and multi["nfcn"] > local["nfcn"]
    assert all(r["x"][2] == 0.4 for r in multi["attempts"])
    assert multi["nfcn"] == sum(a["native_nfcn"] for a in multi["attempts"])
    assert multi["nfcn"] > multi["attempts"][multi["selected"]]["nfcn"]
    tight = run(c, "starts", budget=local["nfcn"] + 1)
    assert tight["exhausted"] and tight["selected"] == 0 and tight["valid"]


def test_gradient_and_residual_accounting():
    c = CASES["units/10/42"]
    g = run(c, "gradient")
    assert g["ngrad"] == g["attempts"][0]["native_ngrad"] > 0
    r = run(c, "least-squares")
    assert r["nfcn"] == r["nresidual"] > r["attempts"][0]["native_nfcn"]
    assert run(CASES["cusp"], "least-squares") is None
    assert run(CASES["cusp"], "gradient") is None


def test_rounding_and_nonidentification():
    c = CASES["rounded"]
    x = np.array([1.04])
    assert c.f(x) == c.target and not c.reached(x, c.f(x))
    assert not CASES["redundant"].identifiable
    point = Case("simple", lambda x: x[0] ** 2, [2.0], [0.1])
    assert run(point, "once")["success"]


def test_warm_start_and_repair_are_scored_as_minuit():
    c = CASES["units/10/42"]
    warmed = run(c, "ls-seed")
    assert warmed["attempts"][0]["seed_only"]
    assert warmed["selected"] == 1
    assert warmed["attempts"][1]["method"] == "once"
    assert warmed["nfcn"] > warmed["attempts"][1]["nfcn"]
    assert warmed["validation_calls"] == 1
    normal = run(CASES["control"], "repair")
    assert len(normal["attempts"]) == 1
    assert normal["success"]
    assert not c.inside([])


def test_tighter_stop_and_gradient_are_independent():
    for method in ("tight", "tight-gradient"):
        a = run(CASES["control"], method)
        assert a["success"]
        assert a["attempts"][0]["goal"] < 1e-8
        assert (a["ngrad"] > 0) == (method == "tight-gradient")


def test_clean_output_file(tmp_path, monkeypatch):
    from run import main

    path = tmp_path / "answer.jsonl"
    monkeypatch.setattr(
        "sys.argv",
        [
            "run.py",
            "--cases",
            "control",
            "--policies",
            "default",
            "--output",
            str(path),
        ],
    )
    main()
    answer = json.loads(path.read_text())
    assert answer["case"] == "control"
    assert answer["success"]


def test_mixed_stages_in_summary():
    from summarize import index

    c = CASES["units/10/42"]
    a = run(c, "ls-seed")
    assert index([a])["ls-seed", c.name]["success"]
    with pytest.raises(ValueError):
        index([a, a])
    a["nfcn"] += 1
    with pytest.raises(AssertionError):
        index([a])


def test_no_applicable_case(monkeypatch, tmp_path):
    from run import main

    monkeypatch.setattr(
        "sys.argv",
        [
            "run.py",
            "--cases",
            "cusp",
            "--policies",
            "gradient",
            "--output",
            str(tmp_path / "empty"),
        ],
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2


def test_matched_basin_inputs(tmp_path):
    from csv import reader

    from paired import prepare, score

    path = tmp_path / "seeds.csv"
    prepare(path)
    with path.open() as stream:
        rows = list(reader(stream))
    assert len(rows) == 1600
    for name, _, _, _, *x in rows:
        c = CASES[name]
        assert c.inside(np.array(x, dtype=float))
        assert score(name, True, c.target, c.solution)
