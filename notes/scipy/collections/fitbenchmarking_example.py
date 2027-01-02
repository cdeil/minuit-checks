"""A peak on a background; the background starts at zero, as in many real peak fits."""
import numpy as np
from iminuit import Minuit

rng = np.random.default_rng(1)
x = np.linspace(0, 10, 200)
truth = (50.0, 5.0, 0.5, 20.0, 1.0)
def model(x, a, mu, sigma, c0, c1):
    return a * np.exp(-0.5 * ((x - mu) / sigma) ** 2) + c0 + c1 * x
err = np.sqrt(model(x, *truth))
y = model(x, *truth) + err * rng.normal(size=x.size)
def chi2(p):
    return np.sum(((y - model(x, *p)) / err) ** 2)
start = np.array([40.0, 4.8, 0.7, 0.0, 0.0])
rules = {
    "FitBenchmarking": lambda s: np.maximum(0.1 * s, 1e-12),
    "10 % of |start|, 0.1 for zero": lambda s: np.where(s == 0, 0.1, 0.1 * np.abs(s)),
    "default of iminuit": None,
}
for name, rule in rules.items():
    m = Minuit(chi2, start)
    m.errordef = 1
    if rule:
        m.errors = rule(start)
    m.migrad()
    print(f"{name:32} chi2 {m.fval:10.2f}  calls {m.nfcn:4d}  valid {m.valid}")
