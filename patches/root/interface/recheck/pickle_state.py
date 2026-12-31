"""Write and replay iminuit pickles using whichever iminuit build is installed."""

import argparse
import json
import pickle
from pathlib import Path

import numpy as np
from iminuit import Minuit


class Objective:
    def __init__(self):
        self.center = 0.25
        self.trace = []

    def __call__(self, x, fixed, y):
        self.trace.append((x, fixed, y))
        x -= self.center
        y += 0.3
        return 2 * x**2 + 0.6 * x * y + 3 * y**2 + 0.25 * fixed


def get_state(state):
    valid, has_cov, status, value, edm, calls, trafo, cov, internal, int_cov = (
        state.__getstate__()
    )
    eps, parameters, mapping, initial = trafo.__getstate__()
    snapshot = (
        valid,
        has_cov,
        status,
        value,
        edm,
        calls,
        eps,
        [p.__getstate__() for p in parameters],
        mapping,
        initial,
        cov.__getstate__(),
        internal,
        int_cov.__getstate__(),
    )
    return json.dumps(snapshot, default=np.ndarray.tolist)


def fit_case(i, kind, up):
    objective = Objective()
    m = Minuit(objective, x=0.15 * i - 1, fixed=1, y=0.12 * i - 0.6)
    m.errordef = up
    m.limits["fixed"] = (-1, 1)
    m.fixed["fixed"] = True
    if kind == "one-sided":
        m.limits["x"] = (-4, None)
        m.limits["y"] = (None, 4)
    elif kind == "two-sided":
        m.limits["x"] = (-3, 3)
        m.limits["y"] = (-3, 3)
    m.migrad().hesse()
    assert m.valid and m.covariance is not None
    objective.trace.clear()
    return m, objective


def write(path):
    corpus = []
    for kind in ("unbounded", "one-sided", "two-sided"):
        for up in (0.5, 1, 2):
            for i in range(12):
                m, objective = fit_case(i, kind, up)
                corpus.append((m, objective, get_state(m._last_state)))

    fixed, fixed_fcn = fit_case(0, "two-sided", 1)
    fixed.values["fixed"] = 5
    separate = fixed._last_state
    assert separate[1].value == 1

    precision, precision_fcn = fit_case(0, "unbounded", 1)
    precision._copy_state_if_needed()
    precision._last_state.precision = 1e-10
    with path.open("wb") as stream:
        pickle.dump((corpus, fixed, fixed_fcn, separate, precision, precision_fcn), stream)


def read(path, allow_distinct):
    with path.open("rb") as stream:
        corpus, fixed, fixed_fcn, separate, precision, precision_fcn = pickle.load(stream)

    shared = 0
    for i, (m, objective, snapshot) in enumerate(corpus):
        assert snapshot == get_state(m._last_state)
        shared += m._last_state is m._fmin._src.state
        objective.center += 0.09
        m.migrad().hesse()
        print(
            "fit", json.dumps((i, m.valid, m.nfcn, get_state(m._last_state), objective.trace))
        )
    print("normal states sharing the saved fit", shared, len(corpus))
    assert allow_distinct or shared == len(corpus)

    fixed_same = fixed._last_state is fixed._fmin._src.state
    fixed_reported = fixed._last_state[1].value
    fixed.migrad()
    print(
        "fixed", fixed_same, fixed_reported, fixed_fcn.trace[0][1], separate.trafo.__getstate__()[3][1]
    )

    print(
        "precision", precision._last_state is precision._fmin._src.state, precision._last_state.precision
    )
    assert not precision_fcn.trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("write", "read"))
    parser.add_argument("snapshot", type=Path)
    parser.add_argument(
        "--allow-distinct", action="store_true", help="Allow a rederived fit state to differ"
    )
    args = parser.parse_args()
    if args.action == "write":
        write(args.snapshot)
    else:
        read(args.snapshot, args.allow_distinct)


if __name__ == "__main__":
    main()
