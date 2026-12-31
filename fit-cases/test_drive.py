import numpy as np
import pytest

from cases import Case
from drive import drive
from run import run


def bowl():
    return Case(
        "bowl",
        lambda x: (x[0] - 2.0) ** 2,
        [1.0, 1.0],
        [0.1, 0.1],
        fixed=(1,),
        bounds=[(0.0, 3.0), (None, None)],
        residual=lambda x: x[:1] - 2,
    )


def test_scoring_after_selection():
    def solve(p):
        assert p.remaining == 1000
        guess = p.fit("least-squares")
        assert p.remaining == 1000 - guess["nfcn"]
        guess["valid"] = False
        out = p.fit("once", guess["x"])
        out["x"][1] = 99.0

    r = drive(bowl(), "check", solve, 1000)
    assert r["selected"] == 1 and r["success"] and r["validation_calls"] == 1
    assert r["outside"] == 0 and r["attempts"][0]["valid"]
    assert (
        drive(bowl(), "seed", lambda p: p.fit("least-squares"), 1000)["selected"]
        is None
    )


@pytest.mark.parametrize("budget", [1, 8, 50, 1000])
def test_matches_once(budget):
    c = bowl()
    actual = drive(c, "once", lambda p: p.fit("once"), budget)
    base = run(c, "once", budget)
    assert {**actual, "seed": base["seed"]} == base


def test_budget():
    def solve(p):
        attempt = p.fit("once", limit=2)
        assert not attempt["valid"] and p.remaining == 6
        p.fit("default", limit=120)
        assert p.remaining == 0
        with pytest.raises(ValueError):
            p.fit("once")

    r = drive(bowl(), "guard", solve, 8)
    assert r["nfcn"] == 8 and r["exhausted"] and not r["success"]


def test_reject():
    def solve(p):
        for method, start in [
            ("gradient", None),
            ("tight-gradient", None),
            ("unknown", None),
            ("once", [2, 1]),
        ]:
            with pytest.raises(ValueError):
                p.fit(method, start)
        p.fit("once")
        for start in ([2, 0], [4, 1], [np.inf, 1], [1]):
            with pytest.raises(ValueError):
                p.fit("once", start)

    assert drive(bowl(), "bounds", solve, 1000)["success"]
