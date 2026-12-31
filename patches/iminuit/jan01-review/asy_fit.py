"""ASY template fits with a growing number of simulated events per template."""

import sys

import numpy as np

from iminuit import Minuit
from iminuit.cost import Template

rng = np.random.default_rng(1)
x = np.linspace(0, 1, 21)
c = 0.5 * (x[1:] + x[:-1])
sig = np.exp(-0.5 * ((c - 0.5) / 0.1) ** 2)
bkg = np.ones_like(c)
sig, bkg = sig / sig.sum(), bkg / bkg.sum()
n = rng.poisson(500 * sig + 2000 * bkg)
print("entries | grad | valid | accurate | s | error s | b | error b | nfcn")
for exponent in (4, 6, 8, 9, 10, 11, 12, 14, 16):
    size = 10.0**exponent
    for grad in (False, True):
        cost = Template(n, x, [size * sig, size * bkg], method="asy")
        m = Minuit(cost, 300, 2500, grad=grad)
        m.migrad()
        m.hesse()
        v, e = m.values, m.errors
        print(f"1e{exponent} | {grad} | {m.valid} | {m.accurate} | {v[0]:.4f} | "
              f"{e[0]:.4f} | {v[1]:.4f} | {e[1]:.4f} | {m.nfcn}")
