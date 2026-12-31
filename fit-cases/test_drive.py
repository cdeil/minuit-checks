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


def test_holdout_cli(tmp_path, monkeypatch):
    import json
    from pathlib import Path

    from drive import main

    method = Path(__file__).parent / "experiments" / "structured.py"
    out = tmp_path / "r.jsonl"
    params = ["drive.py", str(method), "--suite", "holdout", "--output", str(out)]
    params.extend(["--budgets", "300", "--cases", "holdout/oscillation/32/zero"])
    monkeypatch.setattr("sys.argv", params)
    main()
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert [r["policy"] for r in rows] == ["once", "structured"]
    assert all(r["case"] == "holdout/oscillation/32/zero" for r in rows)
    assert rows[1]["attempts"][0]["seed_only"]
    assert all(r["nfcn"] + r["ngrad"] <= 300 for r in rows)
    for invalid in (
        ["--cases", "missing"],
        ["--seeds", "1"],
        ["--budgets", "300", "300"],
        ["--budgets", "0"],
    ):
        monkeypatch.setattr("sys.argv", params + invalid)
        with pytest.raises(SystemExit) as exc:
            main()
        assert exc.value.code == 2


def test_pack_and_validate():
    from copy import deepcopy

    from publish import check, pack

    case = bowl()
    r = run(case, "once", 300)
    check(r, case)
    assert pack(r) == [3, r["nfcn"], 0, 0, 1]
    capped = run(case, "once", 1)
    check(capped, case)
    assert pack(capped) == [4, 1, 0, 0, 1]
    for key, value in (
        ("nfcn", 0),
        ("validation_calls", 0),
        ("selected", None),
        ("score", 10.0),
        ("score", case.target + 0.1 * case.atol),
        ("target", case.target + 0.1 * case.atol),
        ("atol", 10.0),
        ("identifiable", not case.identifiable),
        ("case", "unknown"),
    ):
        with pytest.raises(ValueError):
            check({**r, key: value}, case)
    for key, value in (("start", [0.0, 1.0]), ("native_nfcn", 1), ("seed_only", True)):
        changed = deepcopy(r)
        changed["attempts"][0][key] = value
        with pytest.raises(ValueError):
            check(changed, case)


def test_refuse_partial_records(tmp_path):
    import json

    from publish import load

    case = bowl()
    line = json.dumps(run(case, "once", 300)) + "\n"
    p = tmp_path / "results.jsonl"
    p.write_text(line)
    with pytest.raises(ValueError, match="expected"):
        load(p, {case.name: case})
    p.write_text(line + line)
    with pytest.raises(ValueError, match="unexpected"):
        load(p, {case.name: case})


def test_outside_result():
    import math

    from check_bounds import violations
    from publish import pack

    case = bowl()
    case.bounds = [(-0.85, 0.2), (-0.07, None)]
    x = [math.nextafter(0.2, math.inf), math.nextafter(-0.07, -math.inf)]
    assert list(violations(case, x)) == [("two", 1.0), ("one", 1.0)]
    assert list(violations(case, [0.2, -0.07])) == []
    r = {
        "valid": True,
        "reached": False,
        "selected": 0,
        "exhausted": False,
        "validation_calls": 0,
        "attempts": [{}],
        "nfcn": 7,
        "ngrad": 3,
        "nresidual": 1,
        "outside": 2,
        "nonfinite": 0,
    }
    assert pack(r, extended=True) == [9, 7, 3, 1, 1, 2, 0]
