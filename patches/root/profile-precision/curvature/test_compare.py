"""Small fixtures for the paired trace accounting and independent profile check."""

import io
import json
from contextlib import redirect_stdout

import numpy as np
import pytest
from compare import PARAMETERS, read, summarize


def rows():
    x = np.random.default_rng(0).normal(1, 2, 200)
    mu = x.mean()
    error = x.std() * np.sqrt(np.expm1(1.0 / len(x)))
    parent = [True, 0, 0, [mu, x.std()], [1, 1], None]
    result = [["gauss", 0, parent, {"mu.lower": -error}, [], 11]]
    for kind in ("expdecay", "poisson"):
        failed = [False, 1, 2, [1.0] * len(PARAMETERS[kind]), None, None]
        result.append([kind, 0, failed, {}, [], 3])
    return result, error


def store(path, data):
    path.write_text("".join(json.dumps(r) + "\n" for r in data))


def test_side_survives_without_interval(tmp_path):
    data, error = rows()
    store(tmp_path / "traces-float-1-base.jsonl", data)
    data[0][3]["mu.upper"] = error
    for label in ("double-1-base", "float-1-new", "double-1-new"):
        store(tmp_path / f"traces-{label}.jsonl", data)
    out = io.StringIO()
    with redirect_stdout(out):
        summarize(tmp_path, ["base", "new"], 1, True)
    base, new = out.getvalue().splitlines()
    assert "'missing_vs_new': 1" in base and "'missing_vs_base': 0" in new
    assert "'intervals': 0" in base and "'intervals': 1" in new
    assert "'shared_bad_level': 0" in base and "'new_bad_level': 0" in new
    assert "'new_bad_bracket': 0" in new and "'calls': 17" in new


@pytest.mark.parametrize(
    "change", ["duplicate", "omitted", "side", "failed", "contour"]
)
def test_malformed_trace(tmp_path, change):
    data, _ = rows()
    if change == "duplicate":
        data.append(data[0])
    elif change == "omitted":
        data.pop()
    elif change == "side":
        data[0][3]["extra.lower"] = 1.0
    elif change == "failed":
        data[0][2][0] = False
    elif change == "contour":
        data[0][4] = [[0.0, 1.0]] * 9
    path = tmp_path / "trace.jsonl"
    store(path, data)
    with pytest.raises(ValueError):
        read(path, 1)
