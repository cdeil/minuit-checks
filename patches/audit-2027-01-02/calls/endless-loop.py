from math import nan
from iminuit import Minuit
n = 0
def f(x):
    global n
    n += 1
    if n > 5000: raise RuntimeError("still running after 5000 calls")
    return (x - 1) ** 2
m = Minuit(f, 0, grad=lambda x: [nan if x > 0.4 else 2 * (x - 1)], hessian=lambda x: [[2]])
m.errordef = 1
m.strategy = 2
try: m.migrad(ncall=100); print("done", n)
except RuntimeError as e: print(e)
m = Minuit(lambda *x: sum((v-1)**2 for v in x[:-1]), 0,0,0,0,0); m.errordef=1; m.migrad(ncall=100); print(m.nfcn, m.fmin.has_reached_call_limit, m.valid)
