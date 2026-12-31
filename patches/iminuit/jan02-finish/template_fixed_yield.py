"""Signal yield fixed at zero with sparse templates: how many fits stay valid?"""

import warnings

import numpy as np

from iminuit import Minuit
from iminuit.cost import Template

warnings.simplefilter("ignore")
c = (np.arange(20) + 0.5) / 20
sig, bkg = np.exp(-0.5 * ((c - 0.5) / 0.1) ** 2), np.exp(-6 * c)
sig, bkg = sig / sig.sum(), bkg / bkg.sum()
rng = np.random.default_rng(5)
affected = fixed = free = 0
for _ in range(300):
    ts, tb, n = rng.poisson(300 * sig), rng.poisson(300 * bkg), rng.poisson(300 * bkg)
    cost = Template(n, np.linspace(0, 1, 21), [ts, tb])
    affected += np.any((n > 0) & (tb == 0) & (ts > 0))
    m = Minuit(cost, 0, 300)
    m.fixed[0] = True
    fixed += m.migrad().valid
    free += Minuit(cost, 10, 300).migrad().valid
print("events in a bin that only the signal template fills:", affected, "of 300")
print("valid with the signal fixed at zero:", fixed, "| valid with free yields:", free)
