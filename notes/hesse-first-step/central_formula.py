"""Errors after a fit for functions with relative noise and a constant: number within 2 % of 200, and number more than 10 % off but called accurate."""
import numpy as np, warnings, struct, zlib, sys
from iminuit import Minuit
warnings.simplefilter("ignore"); np.seterr(all="ignore")
def noisy(f, eps):
    def g(a, b):
        v = f(a, b)
        if eps: v *= 1 + eps * (zlib.crc32(struct.pack("dd", a, b)) / 2**31 - 1)
        return v
    return g
def study(how, central, offs=(0, 10, 100, 1e4), epss=(0, 1e-8, 1e-7)):
    for eps in epss:
        row = []
        for off in offs:
            rng = np.random.default_rng(3); N = 200; good = bad = calls = 0
            for k in range(N):
                s = 10 ** rng.uniform(-3, 3, 2); r = rng.uniform(-.95, .95); q = rng.uniform(0, .3); x0 = rng.normal(0, 2, 2); kk = rng.uniform(0, .3)
                f = lambda a, b: off + ((a / s[0]) ** 2 + (b / s[1]) ** 2 - 2 * r * a * b / s[0] / s[1]) / (1 - r * r) + q * (a / s[0]) ** 4 + kk * (a / s[0]) ** 2 * (b / s[1])
                m = Minuit(noisy(f, eps), *(x0 * s * .3)); m.errordef = 1; m.errors = s * .3
                m.strategy.hessian_central_fd = central
                if how == "Nelder-Mead": m.scipy(method="Nelder-Mead")
                else: m.migrad(); m.hesse()
                d = np.max(np.abs(np.array(m.errors) / s - 1)); at = np.max(np.abs(np.array(m.values) / s)) < .02
                good += bool(m.valid and d < .02); bad += bool(m.valid and m.accurate and d > .1 and at); calls += m.nfcn
            row.append(f"{good:3d}/{bad:<3d} {calls/N:4.0f}")
        print(f"  {how:22s} {'central' if central else 'one-sided':9s} noise {eps:<6g} | " + " | ".join(row))
print("columns: constant 0, 10, 100, 1e4; entries: within 2 % / more than 10 % off but accurate, mean calls")
for how in ("Nelder-Mead", "migrad, second hesse"):
    for central in (0, 1):
        study(how, central)
