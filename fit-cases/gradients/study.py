"""Run the classic, bounded, and controlled gradient-probe study."""

import argparse
import csv
import itertools
import os
import platform
import sys
import warnings
from pathlib import Path

import iminuit
import numpy as np
from iminuit import Minuit
from probe import directions, sample

SEEDS = (11, 97, 101, 1231)


def fit(case):
    m = Minuit(case.f, case.start, grad=case.grad)
    m.errordef = case.up
    m.errors[:] = case.step
    if case.bounds:
        m.limits[:] = case.bounds
    for i in case.fixed:
        m.fixed[i] = True
    if case.precision is not None:
        m.precision = case.precision
    m.migrad(ncall=10000, iterate=1, use_simplex=False)
    return m


def benchmarks(suites):
    fits = []
    for case in suites:
        points = [("start", case.start)]
        if case.solution is not None and case.inside(case.solution):
            points.append(("reference", case.solution))
        with warnings.catch_warnings(), np.errstate(all="ignore"):
            warnings.simplefilter("ignore")
            m = fit(case)
        point = list(m.values)
        if case.inside(point):
            points.append(("fit-valid" if m.valid else "fit-invalid", point))
        fits.append((case.name, m.valid, m.nfcn, m.ngrad, m.fval))
        for location, point in points:
            yield case, location, point, np.float64, None
    write("fits.csv", ("case", "valid", "nfcn", "ngrad", "fval"), fits)


def controlled(Case):
    for dimension, dtype, offset, fixed, start, edge in itertools.product(
        (2, 20, 100),
        (np.float32, np.float64),
        (0.0, 1e4),
        (False, True),
        ("start", "reference"),
        (False, True),
    ):
        scales = np.geomspace(1e-6, 1e6, dimension).astype(dtype)
        center = np.zeros(dimension, dtype=dtype)
        z = np.linspace(0.25, 0.75, dimension).astype(dtype)
        if start == "reference":
            z[:] = 0
        if edge:
            center[:2] = scales[:2] / 2
            z[:2] = -0.5
        point = (center + scales * z).astype(dtype)
        bounds = [
            (0.0, float(scale)) if edge and i < 2 else (None, None)
            for i, scale in enumerate(scales)
        ]
        fixed_idx = (dimension - 1,) if fixed else ()

        def f(x, dtype=dtype, center=center, scales=scales, offset=offset):
            z = (np.asarray(x, dtype=dtype) - center) / scales
            return z @ z + dtype(offset)

        def gradient(x, dtype=dtype, center=center, scales=scales):
            z = (np.asarray(x, dtype=dtype) - center) / scales
            return 2 * z / scales

        name = f"controlled/quadratic/{dimension}/{dtype.__name__}-offset{offset:g}-fixed{fixed}-{edge}"
        case = Case(
            name,
            f,
            point.tolist(),
            scales.tolist(),
            grad=gradient,
            bounds=bounds,
            fixed=fixed_idx,
        )
        yield case, start, point, dtype, scales

    def f(x):
        # Smooth function, unstable implementation; absolute FCN error dominated by exp(36).
        return np.exp(36.0 + x[0]) / np.exp(36.0) - 1

    def g(x):
        return np.array([np.exp(x[0])])

    case = Case("controlled/cancelled-fcn/1/offset", f, [0.0], [3e-8], grad=g)
    yield case, "start", case.start, np.float64, None

    def quantized(x):
        return np.round(x[0], 5)

    case = Case(
        "controlled/quantized/1/offset",
        quantized,
        [0.0],
        [1.0],
        grad=lambda x: np.array([1.0]),
    )
    yield case, "start", case.start, np.float64, None

    for edge in (False, True):
        point = [0.0, 0.0] if edge else [1.0, 1.0]
        bounds = [(0.0, None)] * 2 if edge else None
        case = Case(
            "controlled/directional-cancellation/2/" + ("edge" if edge else "interior"),
            lambda x: 1 + x.sum(),
            point,
            [1.0, 1.0],
            grad=lambda x: np.ones(2),
            bounds=bounds,
        )
        yield case, "start", case.start, np.float64, None

    case = Case(
        "controlled/all-fixed/2/fixed",
        lambda x: x @ x,
        [0.5, 0.5],
        [1.0, 1.0],
        grad=lambda x: 2 * x,
        fixed=(0, 1),
    )
    yield case, "start", case.start, np.float64, None


def mutations(case, point, truth, seed, chain_scale):
    free = np.setdiff1d(np.arange(len(truth)), case.fixed)
    yield "correct", truth
    if not len(free):
        return
    yield "factor2", 2 * truth
    rng = np.random.default_rng(seed)
    i = rng.choice(free)
    wrong = truth.copy()
    wrong[i] *= 0.5
    yield "one-half", wrong
    wrong = truth.copy()
    wrong[free] = np.roll(wrong[free], 1)
    if len(free) > 1:
        yield "permute", wrong
    wrong = truth.copy()
    wrong[free[0]] += 1e-2 / case.step[free[0]]
    yield "bias", wrong
    if chain_scale is not None:
        wrong = truth.copy()
        wrong[free[0]] *= chain_scale[free[0]]
        yield "omit-chain", wrong
    if "noise-regression" in case.name:
        wrong = truth.copy()
        wrong[2] -= 9 / point[2]
        yield "omit-nll-log-scale", wrong
    if case.fixed:
        wrong = truth.copy()
        wrong[list(case.fixed)] += 42
        yield "fixed-only", wrong
    if "directional-cancellation" in case.name:
        yield "equal-and-opposite", truth + [0.5, -0.5]


def status(states):
    if "mismatch" in states:
        return "mismatch"
    if "agreement" in states:
        return "agreement"
    return "unresolved"


def rows(case, location, point, dtype, chain_scale):
    x = np.asarray(point, dtype=dtype).astype(float)
    g = np.asarray(case.grad(x), dtype=float)
    if g.shape != x.shape:
        raise ValueError(
            f"wrong gradient shape: {case.name} returned {g.shape} for {x.shape}"
        )
    free = np.setdiff1d(np.arange(len(x)), case.fixed)
    if np.any(~np.isfinite(g[free])):
        return
    seeds = tuple(range(128)) if "directional-cancellation" in case.name else SEEDS
    for seed in seeds:
        for method in ("normal", "sign", "axis"):
            if method == "axis" and seed != seeds[0]:
                continue
            vectors = directions(len(x), seed, 4, method)
            if method == "axis":
                probes = [(len(free), vectors)]
            else:
                probes = [(count, vectors[:count]) for count in (1, 2, 4)]
            for count, v in probes:
                observations = sample(
                    case.f, x, case.step, case.bounds, case.fixed, v, dtype=dtype
                )
                larger = None
                for name, supplied in mutations(case, x, g, seed, chain_scale):
                    measures = observations.assess(supplied)
                    naive = status(observations.single(supplied))
                    one_scale = status(observations.single(supplied, roundoff=True))
                    state = status([r[0] for r in measures])
                    unchanged = np.array_equal(g[free], supplied[free])
                    noise_aware = ""
                    if "quantized" in case.name or "cancelled-fcn" in case.name:
                        noise = 5e-6 if "quantized" in case.name else 2e-14
                        noise_aware = status(
                            [r[0] for r in observations.assess(supplied, noise=noise)]
                        )
                    confirmed = ""
                    if state == "mismatch" and count == 2 and method == "normal":
                        if larger is None:
                            larger = sample(
                                case.f,
                                x,
                                np.asarray(case.step) * 16,
                                case.bounds,
                                case.fixed,
                                v,
                                dtype=dtype,
                            )
                        retry = larger.assess(supplied)
                        confirmed = any(
                            a[0] == b[0] == "mismatch"
                            and np.sign(a[1] - a[2]) == np.sign(b[1] - b[2])
                            for a, b in zip(measures, retry)
                        )
                    yield (
                        case.name,
                        location,
                        len(x),
                        dtype.__name__,
                        seed,
                        method,
                        count,
                        name,
                        unchanged,
                        naive,
                        one_scale,
                        state,
                        confirmed,
                        noise_aware,
                        observations.nfcn,
                        observations.mode.count("inward"),
                        str([r[0] for r in measures]),
                        max((r[-1] for r in measures), default=np.nan),
                    )


HERE = Path(
    os.environ.get(
        "GRADIENT_RESULTS",
        Path(os.environ.get("MINUIT_CHECKS_DATA", Path.home() / "data/minuit-checks"))
        / "tasks/gradients",
    )
)


def write(file, columns, rows):
    HERE.mkdir(parents=True, exist_ok=True)
    with (HERE / file).open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(rows)


def native_witnesses():
    def quadratic(v):
        return float((v[0] - 3) ** 2 + 5 * (v[1] + 1) ** 2)

    def quadratic_gradient(v):
        return np.array([2 * (v[0] - 3), 10 * (v[1] + 1)])

    def quartic(v):
        return float((v[0] - 3) ** 4 + 5 * (v[1] + 1) ** 2)

    def quartic_gradient(v):
        return np.array([4 * (v[0] - 3) ** 3, 10 * (v[1] + 1)])

    vectors = directions(2, 11, 2, "normal")
    for model, f, g in [
        ("quadratic", quadratic, quadratic_gradient),
        ("quartic", quartic, quartic_gradient),
    ]:
        for strategy in range(3):
            callbacks = [
                ("numerical", False),
                ("correct", g),
                ("double", lambda x, grad=g: 2 * grad(x)),
                ("zero", lambda x: np.zeros(2)),
            ]
            for name, grad in callbacks:
                start = np.array([1.0, 1.0])
                m = Minuit(f, start, grad=grad)
                m.strategy = strategy
                with warnings.catch_warnings(record=True) as caught:
                    m.migrad(iterate=1, use_simplex=False)
                x = np.asarray(list(m.values))
                checks = []
                if grad:
                    for point in (start, x):
                        probe = sample(f, point, [0.1, 0.1], None, (), vectors)
                        checks.append(status([r[0] for r in probe.assess(grad(point))]))
                else:
                    checks = ["", ""]
                yield (
                    model,
                    strategy,
                    name,
                    m.valid,
                    m.nfcn,
                    m.ngrad,
                    m.fval,
                    m.fmin.edm,
                    str(x.tolist()),
                    *checks,
                    " | ".join(str(w.message) for w in caught),
                )


def use_fit_cases(parser):
    default = Path(__file__).resolve().parents[1]
    parser.add_argument(
        "--fit-cases",
        type=Path,
        default=os.environ.get("MINUIT_CHECKS_FIT_CASES", default),
        help="benchmark directory (default: MINUIT_CHECKS_FIT_CASES or local checkout)",
    )
    path = parser.parse_args().fit_cases.expanduser().resolve()
    if not (path / "cases.py").is_file():
        parser.error(f"fit-cases directory does not contain cases.py: {path}")
    sys.path.insert(0, str(path))


def main():
    use_fit_cases(argparse.ArgumentParser(description=__doc__))
    from bounded.fixtures import suite as bounded
    from cases import Case, basins
    from classic.fixtures import suite as classic

    cases = [*classic(), *bounded(), *(c for c in basins() if c.fixed)]
    print(
        platform.platform(),
        "Python",
        sys.version.split()[0],
        "NumPy",
        np.__version__,
        "iminuit",
        iminuit.__version__,
    )
    point_rows = itertools.chain(benchmarks(cases), controlled(Case))
    write(
        "results.csv",
        (
            "case",
            "point",
            "n",
            "dtype",
            "seed",
            "method",
            "directions",
            "mutation",
            "unchanged",
            "naive",
            "one_scale",
            "state",
            "confirmed",
            "known_noise",
            "nfcn",
            "inward",
            "per_direction",
            "max_tolerance",
        ),
        itertools.chain.from_iterable(rows(*point) for point in point_rows),
    )
    write(
        "native.csv",
        (
            "model",
            "strategy",
            "gradient",
            "valid",
            "nfcn",
            "ngrad",
            "fval",
            "edm",
            "values",
            "start_probe",
            "answer_probe",
            "warnings",
        ),
        native_witnesses(),
    )


if __name__ == "__main__":
    main()
