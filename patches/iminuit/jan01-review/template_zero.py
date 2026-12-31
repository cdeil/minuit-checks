"""Template fits that start with all yields at zero, on develop and with the patch."""

import warnings

import numpy as np

from iminuit import Minuit
from iminuit.cost import Template

warnings.simplefilter("ignore")
rng = np.random.default_rng(3)
x = np.linspace(0, 1, 11)
c = 0.5 * (x[1:] + x[:-1])
sig = np.exp(-0.5 * ((c - 0.5) / 0.1) ** 2)
bkg = np.exp(-c)
sig, bkg = 1e4 * sig / sig.sum(), 1e4 * bkg / bkg.sum()
n = rng.poisson(0.02 * sig + 0.05 * bkg)
narrow = np.where(np.abs(c - 0.5) < 0.1, sig, 0)
print("method | templates | start | grad | cost(start) | valid | values | nfcn")
for method in ("da", "jsc", "asy"):
    for label, templates, start in (
        ("one", [bkg], (0.0,)),
        ("two", [sig, bkg], (0.0, 0.0)),
        ("two", [sig, bkg], (1e-9, 0.0)),
        ("two", [sig, bkg], (1.0, 1.0)),
        ("narrow", [narrow], (0.0,)),
        ("narrow", [narrow], (100.0,)),
        ("narrow+bkg", [narrow, bkg], (100.0, 0.0)),
    ):
        for use in (False, True):
            cost = Template(n, x, templates, method=method)
            m = Minuit(cost, *start, grad=use)
            m.migrad()
            print(method, label, start, use, f"{cost(*start):.4g}", m.valid,
                  [round(v, 2) for v in m.values], f"{m.fval:.4g}", m.nfcn, sep=" | ")
