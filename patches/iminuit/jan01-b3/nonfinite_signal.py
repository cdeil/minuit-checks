import warnings, numpy as np
from iminuit import Minuit, cost
warnings.simplefilter("ignore")
g = lambda x, m, s: np.exp(-0.5 * ((x - m) / s) ** 2) / (np.sqrt(2 * np.pi) * s)
t = {}
for seed in range(300):
    r = np.random.default_rng(seed); m = Minuit(cost.UnbinnedNLL(r.normal(1, 1, 100), g), 0.0, 3.0); m.migrad()
    k = (m.nfcn_nonfinite > 0, m.valid); t[k] = t.get(k, 0) + 1
print("(nonfinite trials, valid):", t)
m = Minuit(lambda x: np.inf if x < 0 else (x - .1) ** 2, 1.0); m.migrad(); print("inf barrier", m.valid, m.nfcn_nonfinite, m.nfcn); 
print("shown in fmin repr:", "nonfinite" in str(m.fmin).lower() or "finite" in str(m.fmin).lower())
