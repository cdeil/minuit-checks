# FUMILI with two parameters that only enter as a product. Needs iminuit with Minuit.fumili.
import numpy as np
from iminuit import Minuit
from iminuit.cost import LeastSquares
from scipy.optimize import least_squares
x = np.linspace(0, 5, 50); rng = np.random.default_rng(1)
y = 6 * np.exp(-x / 1.5) + 0.5 + rng.normal(0, 0.1, 50)
def model(x, a, b, tau, c): return a * b * np.exp(-x / tau) + c
def model3(x, a, tau, c): return a * np.exp(-x / tau) + c
for name, f, s in (("3 parameters", model3, (1, 1, 0)), ("a*b degenerate", model, (1, 1, 1, 0))):
    for method in ("migrad", "fumili"):
        m = Minuit(LeastSquares(x, y, 0.1, f), *s); getattr(m, method)()
        print(f"{name:15} {method:7} valid {m.valid} cost {m.fval:.4f} calls {m.nfcn} limit {m.fmin.has_reached_call_limit} edm {m.fmin.edm:.2g}", np.array(m.values).round(4))
    r = least_squares(lambda p: (y - f(x, *p)) / 0.1, s, method="lm"); print(f"{name:15} lm      cost {2*r.cost:.4f} nfev {r.nfev}", r.x.round(4))
