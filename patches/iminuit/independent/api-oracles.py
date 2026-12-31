"""Cross-check callable annotations, copy semantics and contour levels."""

from copy import copy
from functools import partial
from math import erfc, log, pi, sqrt
from threading import Lock
from typing import Annotated
import warnings

import numpy as np
from iminuit import Minuit
from iminuit.minuit import _cl_to_errordef
from iminuit.util import describe

Domain = Annotated[float, (0.25, 4.0)]
Markers = np.array([1.0, 3.0])


class Objective:
    def __init__(self):
        self.counter = 0

    def __call__(self, fixed: "Unknown", x: "Domain") -> float:
        self.counter += 1
        return (fixed - 1) ** 2 + (x - 2) ** 2


class ClassLocal:
    Domain = Annotated[float, (-1.0, 3.0)]

    def __call__(self, x: "Domain") -> float:
        return x**2


class Inherited(ClassLocal):
    Domain = Annotated[float, (1.0, 2.0)]


class Overridden(ClassLocal):
    def __call__(self, x: "Domain") -> float:
        return x**2


class ExtendedMinuit(Minuit):
    pass


def arbitrary_annotation(x: "Markers") -> float:
    return x**2


def callable_cases():
    objective = Objective()
    print("describe callable:", describe(objective, annotations=True))
    print("describe partial:", describe(partial(objective, 1.0), annotations=True))
    print("describe class-local alias:", describe(ClassLocal(), annotations=True))
    print("describe inherited method:", describe(Inherited(), annotations=True))
    print("describe independently overridden method:", describe(Overridden(), annotations=True))
    try:
        print("describe arbitrary annotation:", describe(arbitrary_annotation, annotations=True))
    except ValueError as err:
        print("arbitrary annotation error:", err)
    fit = Minuit(partial(objective, 1.0), x=1.5).migrad()
    duplicate = copy(fit)
    shared_callable = fit.fcn._fcn is duplicate.fcn._fcn
    n_calls = fit.nfcn
    duplicate.values["x"] = 3.0
    duplicate.migrad().hesse()
    print("shared callable:", shared_callable, "independent counters:", n_calls == fit.nfcn)
    print("fit and copied values:", fit.values["x"], duplicate.values["x"])
    with_lock = ExtendedMinuit(lambda x: x**2, 1.0)
    with_lock.lock = Lock()
    try:
        duplicate = copy(with_lock)
        print("subclass lock shared:", getattr(duplicate, "lock", None) is with_lock.lock)
    except TypeError as err:
        print("subclass copy error:", err)


def contour_levels():
    fit = Minuit(lambda x, y: x**2 + y**2, 0.1, -0.2).migrad()
    for sigma in (8, 9):
        expected = -2 * log(erfc(sigma / sqrt(2)))
        level = _cl_to_errordef(sigma, 2, 0.68)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            points = fit.mncontour("x", "y", cl=sigma, size=16)
        if len(points):
            distances = np.sum(points**2, axis=1)
            radius_error = np.max(np.abs(distances / expected - 1))
        else:
            radius_error = float("nan")
        print(
            f"contour {sigma} sigma: level {level}, expected {expected}, "
            f"vertices {len(points)}, maximum level error {radius_error}"
        )

    # Independent Gaussian Mills-ratio bounds, expressed in the log domain.
    sigma = 40
    lower = sigma**2 + log(2 * pi) - 2 * log(2 / sigma)
    upper = sigma**2 + log(2 * pi) - 2 * log(2 * sigma / (sigma**2 + 1))
    level = _cl_to_errordef(sigma, 2, 0.68)
    print(
        f"conversion {sigma} sigma: level {level} "
        f"in theoretical interval ({lower}, {upper}) = {lower < level < upper}"
    )


if __name__ == "__main__":
    callable_cases()
    contour_levels()
