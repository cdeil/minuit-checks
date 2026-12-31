"""Show that a separate derivative comparison can catch the supplied gradient.

The optimizer output is observational. The assertions test only the gradients
of this smooth example, so the script allows future optimizer changes.
"""

import argparse
from pathlib import Path

import iminuit
import numpy as np
from iminuit import Minuit


def cost(p):
    x, y = p
    return (x - 3) ** 4 + 5 * (y + 1) ** 2


def gradient(p):
    x, y = p
    return np.array([4 * (x - 3) ** 3, 10 * (y + 1)])


def zero_gradient(p):
    return np.zeros_like(p)


def check_gradient(m, point):
    direction = np.array([0.3, -0.5])
    supplied = m.grad(point) @ direction
    slopes = []
    for h in (1e-4, 5e-5):
        slopes.append(
            (m.fcn(point + h * direction) - m.fcn(point - h * direction)) / (2 * h)
        )
    agrees = np.allclose(slopes, supplied, rtol=1e-6, atol=1e-12)
    return supplied, slopes, agrees


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print-level", type=int, default=0)
    args = parser.parse_args()
    print(f"iminuit {iminuit.__version__}, module {Path(iminuit.__file__).resolve()}")
    start = np.array([1.0, 1.0])
    for level in range(3):
        for callback in (gradient, zero_gradient):
            m = Minuit(cost, start, grad=callback)
            m.strategy = level
            m.print_level = args.print_level
            m.migrad(iterate=1, use_simplex=False)
            summary = (m.valid, m.accurate, m.fval, m.fmin.edm, m.nfcn, m.ngrad)
            answer = np.asarray(list(m.values))
            start_check = check_gradient(m, start)
            answer_check = check_gradient(m, answer)
            assert start_check[-1] == (callback is gradient)
            print(
                f"strategy {level}, {callback.__name__}, valid {summary[0]}, accurate covariance {summary[1]}, "
                f"FCN {summary[2]:.9g}, EDM {summary[3]:.9g}, objective/gradient calls {summary[4:]}, "
                f"start match {start_check[-1]}, answer match {answer_check[-1]}",
                flush=True,
            )
            if level == 1:
                print(
                    f"  start analytic {start_check[0]:.9g}, numeric {start_check[1]}"
                )
                print(
                    f"  answer analytic {answer_check[0]:.9g}, numeric {answer_check[1]}"
                )


if __name__ == "__main__":
    main()
