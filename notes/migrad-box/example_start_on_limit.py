import numpy as np
from iminuit import Minuit
from iminuit.cost import ExtendedBinnedNLL
from scipy.stats import norm

def f(x, y):
    return 10 * (y - 2 - 0.9 * (x - 1)) ** 2 + (x - 1) ** 2
for strategy in (0, 1, 2):
    m = Minuit(f, x=0, y=0); m.limits["x"] = (0, None); m.strategy = strategy; m.migrad()
    first = (m.values["x"], m.values["y"], m.fval, m.valid, m.accurate, m.fmin.edm, m.nfcn)
    m.hesse()
    print(f"strategy {strategy}: x {first[0]:.4g} y {first[1]:.4g} f {first[2]:.4g} valid {first[3]} accurate {first[4]} EDM {first[5]:.1g} calls {first[6]}; error of x after HESSE {m.errors['x']:.3g}; the minimum is 0 at (1, 2)")
m = Minuit(f, x=0.1, y=0); m.limits["x"] = (0, None); m.migrad()
print(f"start at x = 0.1: x {m.values['x']:.4g} f {m.fval:.3g} valid {m.valid}")
# the cost of a prediction of exactly zero
rng = np.random.default_rng(1)
n, xe = np.histogram(rng.normal(0, 1, 1000), bins=20, range=(-3, 3))
model = lambda x, s, mu, sigma: s * norm.cdf(x, mu, sigma)
c = ExtendedBinnedNLL(n, xe, model)
print("cost at the truth", c(1000, 0, 1), "| yield exactly 0:", c(0, 0, 1), "| yield 1e-300:", c(1e-300, 0, 1), "| yield 1e-6:", c(1e-6, 0, 1))
