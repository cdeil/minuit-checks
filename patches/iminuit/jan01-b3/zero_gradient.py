import numpy as np
from scipy.optimize import check_grad
from iminuit import Minuit
t = np.linspace(0, 3, 30)
n = np.random.default_rng(1).poisson(50 * np.exp(-0.7 * t))
def cost(a, b):
    mu = a * np.exp(-b * t); return 2 * np.sum(mu - n * np.log(mu))
def grad(a, b):
    e = np.exp(-b * t); r = 2 * (1 - n / (a * e)); return np.sum(r * e), np.sum(-r * a * e * t)
best = Minuit(cost, 50, 0.7).migrad().fval
for name, g in (("none", None), ("correct", grad), ("doubled", lambda a, b: 2 * np.array(grad(a, b))), ("zero", lambda a, b: (0, 0))):
    for s in (0, 1, 2):
        m = Minuit(cost, 20, 1.5, grad=g); m.strategy = s
        chk = "" if g is None else f"check_grad {check_grad(m.fcn, m.grad, m.values):.1e} |grad| {np.linalg.norm(m.grad(m.values)):.0f}"
        m.reset(); m.migrad()
        print(f"{name:8s} s{s} valid={m.valid} accurate={m.accurate} above minimum {m.fval-best:8.2g} edm {m.fmin.edm:.1e} nfcn {m.nfcn} ngrad {m.ngrad} {np.round(m.values,3)} {np.round(m.errors,3)} {chk}")
print("tol against strategy")
for tol, s in ((0.1, 1), (0.01, 1), (0.001, 1), (0.1, 2)):
    d = []; c = 0
    for seed in range(200):
        r = np.random.default_rng(seed); n = r.poisson(50 * np.exp(-0.7 * t))
        ref = Minuit(cost, 50, 0.7); ref.strategy = 2; ref.tol = 1e-6; ref.migrad()
        m = Minuit(cost, *(r.uniform(20, 80), r.uniform(0.2, 1.5))); m.tol = tol; m.strategy = s; m.migrad()
        d.append(m.fval - ref.fval); c += m.nfcn
    print(f"tol {tol} strategy {s}: median distance {np.median(d):.1e} max {max(d):.1e} mean calls {c/200:.0f}")
