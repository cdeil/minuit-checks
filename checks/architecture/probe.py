"""Count actual callbacks across the public Minuit API. See probe.md."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from io import StringIO
from platform import python_version

import iminuit
import numpy as np
from iminuit import Minuit


def callbacks():
    values = []
    gradients = []

    def f(x, y):
        values.append((x, y))
        return (x - 1) ** 2 + (y - 2) ** 2

    def grad(x, y):
        gradients.append((x, y))
        return [2 * (x - 1), 2 * (y - 2)]

    m = Minuit(f, 0, 0, grad=grad)
    print("operation   delta F   delta G   nfcn   ngrad   fmin.nfcn   fmin.ngrad")
    for name, run in [
        ("MIGRAD", m.migrad),
        ("HESSE", m.hesse),
        ("MINOS(x)", lambda: m.minos("x")),
        ("profile", lambda: m.profile("x", size=7)),
        ("mnprofile", lambda: m.mnprofile("x", size=7)),
        ("mncontour", lambda: m.mncontour("x", "y", size=8)),
    ]:
        n, g = len(values), len(gradients)
        run()
        assert m.valid and m.nfcn == len(values) and m.ngrad == len(gradients)
        print(
            f"{name:<10} {len(values) - n:>8} {len(gradients) - g:>9}"
            f" {m.nfcn:>6} {m.ngrad:>7} {m.fmin.nfcn:>11} {m.fmin.ngrad:>12}"
        )
    print("MINOS(x) calls in m.merrors['x'].nfcn", m.merrors["x"].nfcn)
    print("scalar input type", type(values[0][0]).__name__)
    m.reset()
    assert m.fmin is None and (m.nfcn, m.ngrad) == (0, 0)


def arrays():
    seen = []

    def f(x):
        seen.append(x)
        return (x[0] - 1) ** 2 + (x[1] - 2) ** 2

    m = Minuit(f, [0.0, 0.0])
    m.migrad()
    assert m.valid and len(seen) == m.nfcn
    print(
        "array inputs",
        len(seen),
        "own data",
        sum(x.flags.owndata for x in seen),
        "first input after fitting",
        seen[0],
    )


def printing():
    first = Minuit(lambda x: x**2, 1)
    second = Minuit(lambda x: x**2, 1)
    before = first.print_level
    stream = StringIO()
    try:
        first.print_level = 2
        with ThreadPoolExecutor(max_workers=1) as pool:
            other = pool.submit(lambda: second.print_level).result()
        print(
            "levels (first, second, second in worker)",
            first.print_level,
            second.print_level,
            other,
        )
        with redirect_stdout(stream):
            second.migrad()
    finally:
        first.print_level = before
    print("second fit wrote to redirected stdout", bool(stream.getvalue()))
    print("restored levels", first.print_level, second.print_level)


def contours():
    def f(x, y, z):
        return x**2 + y**2 + (z - x + 2 * y) ** 2

    # For two parameters the chi-square CDF at 1 is 1 - exp(-1/2).
    cl = -np.expm1(-0.5)
    print("experimental  points   outside 1%   max score error   calls")
    for experimental in (False, True):
        for size in (8, 64):
            m = Minuit(f, 0, 0, 0)
            m.errors = 0.1
            m.migrad()
            before = m.nfcn
            xy = m.mncontour("x", "y", cl=cl, size=size, experimental=experimental)
            assert len(xy) == size + 1 and np.array_equal(xy[0], xy[-1])
            error = abs(np.sum(xy[:-1] ** 2, axis=1) - 1)
            print(
                f"{experimental!s:>12} {size:>7} {sum(error > 0.01):>12}"
                f" {max(error):>17.8g} {m.nfcn - before:>7}"
            )


if __name__ == "__main__":
    print(
        "Python",
        python_version(),
        "iminuit",
        iminuit.__version__,
        "NumPy",
        np.__version__,
    )
    callbacks()
    arrays()
    printing()
    contours()
