# A parameter with one limit, started very close to it. The minimum of (x - 0.5)^2 is at 0.5.
import numpy as np
import iminuit
from iminuit import Minuit
print(iminuit.__version__)
def f(x): return (x - 0.5) ** 2
for limit in ((0, None), (0, 10), (0, 1e6), (None, 1)):
    for start in (1e-12, 1e-9, 1e-6, 1e-3, 0.1):
        s = start if limit != (None, 1) else 1 - start
        m = Minuit(f, x=s); m.errordef = 1; m.limits["x"] = limit
        m.migrad()
        print(f"limits {limit!s:12} start {s:<10g} -> x {m.values['x']:.6g} +- {m.errors['x']:.3g} valid {m.valid} accurate {m.accurate} calls {m.nfcn} edm {m.fmin.edm:.2g}")
