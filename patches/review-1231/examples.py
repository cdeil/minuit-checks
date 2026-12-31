import iminuit, numpy as np, tracemalloc, resource
from iminuit import Minuit
print("iminuit", iminuit.__version__)
# seed-edm
m = Minuit(lambda x, y: (x - 1) ** 2 + (y - 2) ** 2 + 120, x=3, y=3)
m.fixed = True
m.migrad()
print("all fixed: fval", m.fval, "edm", m.fmin.edm, "valid", m.valid)
# fixed-limit-value
seen = []
def f(a, b):
    seen.append(a); return (b - a) ** 2
m = Minuit(f, a=0, b=0); m.limits["a"] = (-1, 1); m.fixed["a"] = True
m.values["a"] = 2
m.migrad()
print("fixed a: reported", m.values["a"], "function saw", set(seen), "b =", round(m.values["b"], 4))
# simplex leak
def g(*x): return float(np.sum((np.asarray(x) - 1) ** 2 * np.arange(1, len(x) + 1)))
n = 200
r0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
for k in range(3):
    m = Minuit(g, *np.zeros(n)); m.simplex(ncall=200000)
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print("simplex run", k, "nfcn", m.nfcn, "max RSS grew by MB", round((r - r0) / 1e6, 1))
