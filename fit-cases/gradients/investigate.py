"""Reproduce the benchmark false alarm and precision witnesses."""

import argparse

import numpy as np
from probe import directions, sample
from study import fit, use_fit_cases


def main():
    use_fit_cases(argparse.ArgumentParser(description=__doc__))
    from classic.fixtures import suite

    case = next(c for c in suite() if c.name == "classic/griewank/100/wide")
    m = fit(case)
    x = np.asarray(list(m.values))
    grad = np.asarray(m.grad(x))
    vectors = directions(len(x), 101, 2, "normal")
    print(
        case.name, m.valid, m.fval, "EDM", m.fmin.edm, "nfcn", m.nfcn, "ngrad", m.ngrad
    )
    for multiplier in (0.25, 1, 4, 16, 64):
        probes = sample(
            m.fcn,
            x,
            np.asarray(case.step) * multiplier,
            case.bounds,
            case.fixed,
            vectors,
        )
        print("Griewank, step multiplier", multiplier, probes.assess(grad))

    def float32_offset(p):
        z = np.float32(p[0])
        return z * z + np.float32(1e4)

    v = np.ones((1, 1))
    for multiplier in (1, 4, 16):
        probes = sample(
            float32_offset, [1.0], [multiplier], None, (), v, dtype=np.float32
        )
        print(
            "float32 offset, step multiplier",
            multiplier,
            "correct",
            probes.assess([2]),
            "double",
            probes.assess([4]),
        )

    def cancelled(p):
        return np.exp(36.0 + p[0]) / np.exp(36.0) - 1

    probes = sample(cancelled, [0.0], [3e-8], None, (), v)
    stable = sample(lambda p: np.expm1(p[0]), [0.0], [3e-8], None, (), v)
    print(
        "Internal cancellation",
        probes.assess([1]),
        "noise-aware",
        probes.assess([1], noise=2e-14),
        "stable FCN",
        stable.assess([1]),
    )

    probes = sample(lambda p: abs(p[0]), [0.0], [1.0], None, (), v)
    one_side = sample(lambda p: abs(p[0]), [0.0], [1.0], [(0.0, None)], (), v)
    print(
        "Cusp: symmetric with g=0",
        probes.assess([0]),
        "inward with g=1",
        one_side.assess([1]),
    )


if __name__ == "__main__":
    main()
