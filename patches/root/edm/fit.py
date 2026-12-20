"""Reproduce the early exit and compare one MIGRAD pass with default retries."""

from itertools import product

from iminuit import Minuit


def fit(start, step, offset, analytic, passes):
    def objective(x):
        return (x * x - 1) ** 2 + offset

    def gradient(x):
        return [4 * x * (x * x - 1)]

    m = Minuit(objective, x=start, grad=gradient if analytic else None)
    m.errors[0] = step
    m.migrad(iterate=passes)
    return m


if __name__ == "__main__":
    for offset in (0, -2, 42):
        m = fit(0.2, 1e-5, offset, False, 1)
        print("first", offset, m.values[0], m.fval, m.valid, m.fmin.edm, m.nfcn)

    for passes in (1, 5):
        good = missed = rejected = calls = 0
        for args in product(
            (0.02, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.5),
            (1, 0.1, 0.01, 0.001, 1e-4, 1e-5, 1e-6),
            (-2, 0, 42),
            (False, True),
        ):
            m = fit(*args, passes)
            calls += m.nfcn
            if not m.valid:
                rejected += 1
            elif (m.values[0] ** 2 - 1) ** 2 < 0.01:
                good += 1
            else:
                missed += 1
        assert good + missed + rejected == 336
        print(
            "passes",
            passes,
            "ok",
            good,
            "valid_miss",
            missed,
            "invalid",
            rejected,
            "calls",
            calls,
        )
