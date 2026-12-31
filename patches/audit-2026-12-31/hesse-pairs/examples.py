"""Short explicit-HESSE examples at the exact minimum, without a minimization."""

from math import expm1, sqrt

from iminuit import Minuit, __version__


def run(cost, step):
    calls = []

    def counted(*args):
        calls.append(args)
        return cost(*args)

    fit = Minuit(counted, *([0.0] * cost.__code__.co_argcount))
    fit.errordef = 1.0
    fit.strategy = 1
    fit.errors = step
    fit.hesse()
    if fit.nfcn != len(calls):
        raise ValueError("Unexpected callback count")
    return fit, calls


def main():
    print("iminuit", __version__)
    for offset, step in [(0, 1), (0, 1000), (1e7, 1), (1e7, 1000)]:

        def quartic(x, *, zero=offset):
            return zero + x * x * (1 + x * x)

        m, calls = run(quartic, step)
        print(
            "quartic", offset, step, m.errors[0], m.fmin.has_accurate_covar, len(calls)
        )
        print("probes", [x for (x,) in calls])

    def term(t):
        return 2 * (expm1(t) - t)

    for offset in (0, 1e5):

        def poisson(x, y, *, zero=offset):
            return zero + term(x) + term(y) + term(x + y)

        m, calls = run(poisson, 1 / sqrt(2))
        print(
            "poisson",
            offset,
            m.covariance[0, 0],
            m.covariance[0, 1],
            m.fmin.has_accurate_covar,
            len(calls),
        )


if __name__ == "__main__":
    main()
