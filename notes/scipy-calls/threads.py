"""Fit with a fixed parameter while SciPy calls the function from several threads.

Needs SciPy 1.16 or later. The minimum is x = 0 (fixed), 1, 2, 3, 4.
"""

import time
from multiprocessing.pool import ThreadPool

import numpy as np

from iminuit import Minuit


def fcn(x):
    time.sleep(1e-4)  # the interpreter switches threads here
    return np.sum((x - np.arange(5)) ** 2)


with ThreadPool(4) as pool:
    for fixed in (False, True):
        m = Minuit(fcn, np.full(5, 0.5))
        m.values[0] = 0
        m.fixed[0] = fixed
        m.scipy(options={"workers": pool.map})
        print("fixed" if fixed else "free", "valid" if m.valid else "invalid", np.round(m.values, 3))
