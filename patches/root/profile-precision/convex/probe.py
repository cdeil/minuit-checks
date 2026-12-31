"""Replay public iminuit MINOS and contour APIs against independent profiles."""

import argparse
import hashlib
import itertools
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from models import NAMES, PLOT, model
from oracle import Oracle

CONFIDENCE = 0.68
CONTOUR_LEVEL = -2 * math.log1p(-CONFIDENCE)
SIZE = 8
VERSIONS = ("base", "pre", "guarded", "two-starts", "failed-point")


def scan(
    minuit, data, oracle, references, offset, gradient, precision, parent_mode, debug
):
    counts = [0, 0, 0, 0]
    dtype = np.float32 if precision == "float" else np.float64

    def cost(*p):
        counts[0] += 1
        if not all(map(math.isfinite, p)):
            counts[2] += 1
            return dtype(np.nan)
        result = data.evaluate(np.asarray(p, dtype=dtype), offset=offset)
        assert result.dtype == dtype
        return result

    def grad(*p):
        counts[1] += 1
        if not all(map(math.isfinite, p)):
            counts[3] += 1
            return np.full(len(p), np.nan, dtype=dtype)
        result = data.evaluate(np.asarray(p, dtype=dtype), order=1)
        assert result.dtype == dtype
        return result

    start = np.zeros(len(NAMES))
    if data.lower is not None:
        idx, bound = data.lower
        start[idx] = bound + 0.2
    m = minuit(cost, *start, name=NAMES, grad=grad if gradient == "grad" else None)
    if data.lower is not None:
        m.limits[idx] = (bound, None)
    m.errors = 0.2
    m.precision = 1e-7 if precision == "float" else None
    m.print_level = 3 if debug else 0

    def measure(action):
        before = np.array(counts)
        result = action()
        assert counts[:2] == [m.nfcn, m.ngrad]
        return result, (np.array(counts) - before).tolist()

    if parent_mode == "direct":
        _, parent_calls = measure(lambda: m.migrad(iterate=1, use_simplex=False))
    else:
        _, parent_calls = measure(m.migrad)
    parent = np.array(m.values)
    row = {
        "parent": {
            "calls": parent_calls,
            "valid": m.valid,
            "covariance": m.accurate,
            "point": parent.tolist(),
            "value": m.fval,
            "gap": float(data.evaluate(parent) - oracle.minimum.value),
            "edm": m.fmin.edm,
        },
        "minos": {},
        "contour": None,
    }
    if not m.valid:
        return row
    for idx, name in enumerate(NAMES):
        _, calls = measure(lambda name=name: m.minos(name))
        me = m.merrors[name]
        sides = []
        for side in ("lower", "upper"):
            endpoint = float(parent[idx] + getattr(me, side))
            exact, clipped = references[idx, side]
            # A clipped endpoint can coincide with the true minimum. Normalize
            # its coordinate error by the scan length on the other side.
            span = exact - oracle.minimum.point[idx]
            if abs(span) < 1e-8:
                other = "upper" if side == "lower" else "lower"
                span = references[idx, other][0] - oracle.minimum.point[idx]
            at_limit = getattr(me, f"at_{side}_limit")
            lower = (
                data.lower[1]
                if data.lower is not None and idx == data.lower[0]
                else -np.inf
            )
            feasible = endpoint >= lower - 1e-12
            level = None
            if feasible:
                level = oracle.level({idx: max(endpoint, lower)})
            error = float(abs(endpoint - exact) / abs(span))
            valid = getattr(me, f"{side}_valid")
            sides.append(
                {
                    "valid": valid,
                    "limit": at_limit,
                    "exact_limit": clipped,
                    "coordinate": endpoint,
                    "exact": exact,
                    "coordinate_error": error,
                    "level": level,
                    "accurate": valid
                    and feasible
                    and at_limit == clipped
                    and error <= 0.03
                    and (clipped or abs(level - 1) <= 0.03),
                }
            )
        row["minos"][name] = {
            "calls": calls,
            "reported_fcn": me.nfcn,
            "sides": sides,
            "valid": me.is_valid,
        }
    pts, calls = measure(lambda: m.mncontour(*PLOT, cl=CONFIDENCE, size=SIZE))
    vertices = []
    for pt in pts[:-1]:
        fixed = dict(zip(PLOT, pt))
        if data.lower is not None and data.lower[0] in fixed:
            idx, bound = data.lower
            if fixed[idx] < bound - 1e-12:
                vertices.append(None)
                continue
            fixed[idx] = max(fixed[idx], bound)
        vertices.append(oracle.level(fixed))
    complete = (
        len(pts) == SIZE + 1
        and np.array_equal(pts[0], pts[-1])
        and len(np.unique(pts[:-1], axis=0)) == SIZE
    )
    row["contour"] = {
        "calls": calls,
        "points": pts.tolist(),
        "levels": vertices,
        "complete": complete,
        "accurate": complete
        and all(v is not None and abs(v / CONTOUR_LEVEL - 1) <= 0.03 for v in vertices),
    }
    return row


def replay(variant, select, parent_mode, debug):
    import iminuit
    from iminuit import _core

    expected = Path.cwd() / variant / "iminuit"
    for module in (iminuit, _core):
        if Path(module.__file__).resolve().parent != expected:
            raise RuntimeError(f"Unexpected origin for {module.__name__}")
    path = Path(_core.__file__)
    print(variant, expected.relative_to(Path.cwd()), path.name, flush=True)
    rows = {}
    for kind, seed, bounded in itertools.product(
        ("binomial", "calibration"), range(2), (False, True)
    ):
        data = model(kind, seed, bounded)
        oracle = Oracle(data)
        references = {
            (idx, side): oracle.endpoint(idx, sign)
            for idx in range(len(NAMES))
            for sign, side in ((-1, "lower"), (1, "upper"))
        }
        for offset, gradient, precision in itertools.product(
            (0, 1024, 4096), ("numerical", "grad"), ("float", "double")
        ):
            limits = "lower" if bounded else "free"
            key = f"{kind}/{seed}/{limits}/{offset}/{gradient}/{precision}"
            if select.search(key):
                rows[key] = scan(
                    iminuit.Minuit,
                    data,
                    oracle,
                    references,
                    offset,
                    gradient,
                    precision,
                    parent_mode,
                    debug,
                )
    if not rows:
        raise ValueError("No matching cases")
    return {
        "variant": variant,
        "parent_mode": parent_mode,
        "core_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": rows,
        "versions": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "iminuit": iminuit.__version__,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", help="build subdirectory to test")
    parser.add_argument("output", type=Path)
    parser.add_argument("--select", type=re.compile, default=re.compile("."))
    parser.add_argument("--parent", choices=("default", "direct"), default="default")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
    result = replay(args.variant, args.select, args.parent, args.debug)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
