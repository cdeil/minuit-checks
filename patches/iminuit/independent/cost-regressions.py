"""Compare difficult, analytically tractable public cost inputs across patches."""

from math import log
import warnings

import numpy as np
from iminuit.cost import (
    LeastSquares,
    NormalConstraint,
    Template,
    poisson_chi2,
    template_nll_asy,
)


def show(label, expected, evaluate):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            actual = evaluate()
        except Exception as err:
            detail = str(err).partition("\n")[0]
            actual = f"{type(err).__name__}: {detail}"
    print(f"{label}: expected {expected}; got {actual}; warnings {len(caught)}")


def soft_l1():
    def model(x, a):
        return x * a

    def gradient(x, a):
        return x[None, :]

    c = LeastSquares([1e200], [1e-300], [1e-200], model, grad=gradient, loss="soft_l1")
    return c.grad(0.0)


def weighted_template():
    c = Template(
        [[0.0, 0.0], [1e5, 1e10]],
        [0, 1, 2],
        [[[1e-310, 1.0], [1.0, 1.0]], [0.0, 1.0]],
        method="asy",
    )
    return c.grad(0.0, 1e5)


def unconstrained_coordinate():
    c = NormalConstraint(("x", "y"), (0.0, 0.0), [1.0, 2.0])
    c.covariance = [np.inf, 2.0]
    return c(3.0, 1.0), c.grad(3.0, 1.0)


if __name__ == "__main__":
    show("ASY, tiny mean", -log(1e-309), lambda: template_nll_asy(0, 1e-309, 1.0))
    show(
        "ASY, Poisson limit",
        3 - 4 * log(3) + log(24),
        lambda: template_nll_asy(4, 3.0, 1e-308),
    )
    show("soft-L1 small influence and large standardized derivative", [-2e300], soft_l1)
    show("ASY weighted template, zero yield", [1e305, 5e-6], weighted_template)
    show(
        "NormalConstraint with one unconstrained coordinate",
        (0.5, [0.0, 1.0]),
        unconstrained_coordinate,
    )
    show(
        "Poisson deviance with a non-native integer dtype",
        2 * (3 * log(3 / 2.5) + 2.5 - 3),
        lambda: poisson_chi2(np.array([3], dtype=np.dtype(np.int64).newbyteorder("S")), [2.5]),
    )
