"""Capture live Python warnings and the Minuit2 sink independently."""

import io
import warnings
from contextlib import redirect_stdout

from iminuit import Minuit, __version__
from iminuit._core import MnPrint


def run(label, operation, result):
    with warnings.catch_warnings(record=True) as caught, redirect_stdout(io.StringIO()) as log:
        warnings.simplefilter("always")
        operation()
    print(label, result())
    captured = log.getvalue().splitlines()
    print("  print messages", [line for line in captured if line.startswith(("W ", "E "))])
    print("  Python warnings", [type(item.message).__name__ for item in caught])


def clipped(level):
    fit = Minuit(lambda x, y: (x - .1) ** 2 + y**2, x=.1, y=0)
    fit.limits = ((0, .2), (-.2, .2))
    fit.print_level = level
    return fit


def main():
    print("iminuit", __version__, "initial global level", MnPrint.global_level)
    for level in (0, 1):
        print("level", level)
        fit = clipped(level)
        run("line", lambda: fit.migrad(iterate=1, use_simplex=False),
            lambda: (fit.valid, fit.fmin.edm, fit.values["x"]))
        fit = Minuit(lambda x, y: x**2 + y**2, x=2., y=1.)
        fit.print_level = level
        run("budget", lambda: fit.migrad(ncall=1, iterate=1, use_simplex=False),
            lambda: (fit.valid, fit.fmin.has_reached_call_limit))
        fit = clipped(level)
        with redirect_stdout(io.StringIO()):
            fit.migrad()
        run("MINOS", lambda: fit.minos("x"),
            lambda: (fit.merrors["x"].is_valid, fit.merrors["x"].at_lower_limit, fit.merrors["x"].at_upper_limit))
        contours = []
        run("contour", lambda: contours.append(fit.mncontour("x", "y", size=16)),
            lambda: len(contours[0]))
    print("final global level", MnPrint.global_level)


if __name__ == "__main__":
    main()
