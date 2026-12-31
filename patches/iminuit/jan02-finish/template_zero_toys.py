"""Template fits with sampled (integer) templates, started with all yields at zero.

Counts how often the fit is valid and how often it finds the lowest known minimum,
and checks if the wrong end points are local minima of the cost.
"""

import warnings

import numpy as np

from iminuit import Minuit
from iminuit.cost import Template

warnings.simplefilter("ignore")
x = np.linspace(0, 1, 11)
c = 0.5 * (x[1:] + x[:-1])
sig = np.exp(-0.5 * ((c - 0.5) / 0.1) ** 2)
bkg = np.exp(-c)
sig, bkg = sig / sig.sum(), bkg / bkg.sum()
print("method | grad | templates | valid | right minimum | wrong and valid | of these: local minimum")
for method in ("da", "jsc", "asy"):
    for grad in (False, True):
        for ntemp in (1, 2):
            rng = np.random.default_rng(5)
            count = np.zeros(4, dtype=int)
            for _ in range(100):
                # different binning content per toy
                ts, tb = rng.poisson(1e4 * sig), rng.poisson(1e4 * bkg)
                n = rng.poisson((200 * sig if ntemp == 2 else 0) + 500 * bkg)
                templates = [ts, tb] if ntemp == 2 else [tb]
                cost = Template(n, x, templates, method=method)
                m = Minuit(cost, *[0.0] * ntemp, grad=grad).migrad()
                ref = Minuit(cost, *([200, 500] if ntemp == 2 else [500])).migrad()
                right = np.allclose(m.values, ref.values, atol=0.1 * max(ref.errors))
                wrong = m.valid and not right
                local = False
                if wrong:
                    # all small steps into the allowed region increase the cost
                    v = np.array(m.values)
                    steps = [s * np.eye(ntemp)[i] * h for i in range(ntemp)
                             for s in (-1, 1) for h in (1e-3, 1e-2)]
                    local = all(cost(*(v + s)) >= m.fval - 1e-4 for s in steps
                                if np.all(v + s >= 0))
                count += (m.valid, right, wrong, local)
            print(method, grad, ntemp, *count, sep=" | ")
