# A Poisson fit whose cost is inf where the model is negative. No FitBenchmarking, no Mantid.
import numpy as np
from iminuit import Minuit
import iminuit; print(iminuit.__version__)
x = np.linspace(0, 10, 50); rng = np.random.default_rng(1)
n = rng.poisson(20 * np.exp(-0.5 * (x - 5) ** 2) + 0.3)
for bad in (np.inf, np.nan, 1e308, 1e100, 1e10):
    for b0 in (0.0, 1e-3, 1.0):
        calls = []
        def cost(p):
            calls.append(np.array(p)); mu = p[0] * np.exp(-0.5 * ((x - p[1]) / p[2]) ** 2) + p[3]
            return 2 * float(np.sum(mu - n * np.log(mu))) if (mu > 0).all() else bad
        m = Minuit(cost, [10, 4.5, 0.5, b0]); m.migrad(); k = next((i for i, c in enumerate(calls) if np.isnan(c).any()), None)
        print(f"outside {bad} background start {b0}: valid {m.valid} cost {m.fval:.5g} values {np.array(m.values).round(3)} calls {m.nfcn}, first NaN parameter at call {k}")
