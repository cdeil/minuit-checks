"""Checks of the packs and of the scoring. Run with pytest."""

import re

import numpy as np
import pytest

from fitting import Answer
from problems import build
from trial import (
    ARMS,
    CONTROLS,
    REPEATS,
    order,
    pack,
    plan,
    references,
    score,
    sign_test,
)

SEED = 1
BUILT = build(SEED)


@pytest.mark.parametrize("name", BUILT)
def test_public_text(name):
    p = BUILT[name]
    space = {}
    exec(p.box, space)
    x = np.array(p.case.start) + 1e-3 * np.minimum(1, np.abs(p.case.start) + 1e-6)
    start = np.array(p.case.start)
    change = space["cost"](x) - space["cost"](start)
    np.testing.assert_allclose(change, p.case.exact(x) - p.case.exact(start), atol=2)
    assert ("gradient" in space) == p.public["has_gradient"]
    text = p.public["description"].lower()
    for word in ("control", "noise", "nan", "basin", "valley", "trap"):
        assert not re.search(rf"\b{word}\b", text.replace("one standard error", "")), (
            word
        )


@pytest.mark.parametrize("name", BUILT)
def test_gradient(name):
    c = BUILT[name].case
    r = np.random.default_rng(0)
    unit = 1e-9 if name == "nanometres" else 1
    x = np.array(c.start) + 0.05 * unit * r.random(c.n)
    d = 1e-4 * unit * r.normal(size=c.n)
    a, b = ((c.exact(x + h * d) - c.exact(x - h * d)) / (2 * h) for h in (1, 0.5))
    np.testing.assert_allclose((4 * b - a) / 3, c.grad(x) @ d, rtol=1e-5)


def test_pack_and_plan(tmp_path):
    pack(SEED, tmp_path)
    labels = order(SEED)
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(labels)
    for p in tmp_path.iterdir():
        assert {f.name for f in p.iterdir()} == {
            "problem.json",
            "cost.bin",
            "fitting.py",
            "TASK.md",
        }
    rows = list(plan(SEED))
    assert len(rows) == len(set(rows)) == len(labels) * len(ARMS) * REPEATS
    assert set(CONTROLS) < set(BUILT) and len(CONTROLS) == 5


def test_score():
    p, name = BUILT["plain"], "plain"
    ref = references(SEED)[name]
    right = Answer("minimum", ref["x"], ref["sigma"], ref["interval"])
    assert score(p, ref, right)["passed"]
    for field, value in {
        "conclusion": "unresolved",
        "values": (np.array(ref["x"]) + 0.2).tolist(),
        "errors": (1.2 * np.array(ref["sigma"])).tolist(),
        "interval": (ref["interval"][0], ref["interval"][1] + 0.1),
    }.items():
        wrong = Answer(**(vars(right) | {field: value}))
        out = score(p, ref, wrong)
        assert not out["passed"] and not out[field]
    assert not score(p, ref, Answer("minimum"))["passed"]
    assert score(p, None, Answer("no_minimum"))["passed"]
    assert not score(p, None, right)["passed"]


def test_sign_test():
    assert sign_test(6, 0) == pytest.approx(0.03125)
    assert sign_test(5, 0) > 0.05
    assert sign_test(8, 1) < 0.05 < sign_test(7, 1)
    assert sign_test(0, 0) == 1
