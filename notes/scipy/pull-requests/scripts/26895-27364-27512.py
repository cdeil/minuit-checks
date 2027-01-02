# shgo: who wins when constraints are given twice, and other neighbouring cases of several pull requests
import warnings, numpy as np, scipy
from scipy.optimize import shgo, NonlinearConstraint
warnings.simplefilter("ignore"); print("scipy", scipy.__version__)
le = lambda a: {"type": "ineq", "fun": lambda x: a - x[0]}
f = lambda x: (x[0] - 2.0) ** 2
def p(n, r): print(f"{n:52s}", r.success, None if r.x is None else np.round(r.x, 4), r.fun if r.fun is None else round(float(np.ravel(r.fun)[0]), 5))
def q(n, fn):
    try: p(n, fn())
    except Exception as e: print(f"{n:52s}", type(e).__name__, str(e)[:90])
for m in ("SLSQP", "COBYLA", "COBYQA"):
    q(m + " global x<=.6, local x<=.75", lambda: shgo(f, [(0, 1)], constraints=le(.6), minimizer_kwargs={"method": m, "constraints": le(.75)}))
    q(m + " global x<=.9, local x<=.75", lambda: shgo(f, [(0, 1)], constraints=le(.9), minimizer_kwargs={"method": m, "constraints": le(.75)}))
q("x<=.6, no local", lambda: shgo(f, [(0, 1)], constraints=le(.6), minimizer_kwargs={"method": "SLSQP"}))
q("L-BFGS-B, global x<=.6", lambda: shgo(f, [(0, 1)], constraints=le(.6), minimizer_kwargs={"method": "L-BFGS-B"}))
q("empty local list, global x<=.6", lambda: shgo(f, [(0, 1)], constraints=le(.6), minimizer_kwargs={"constraints": ()}))
q("infty_constraints False, x<=.6", lambda: shgo(f, [(0, 1)], constraints=le(.6), options={"infty_constraints": False}))
g = lambda x: -5.0 if x[0] in (0.0, 1.0) else 0.0
q("spikes -5 at the corners", lambda: shgo(g, [(0, 1)], n=20, sampling_method="sobol"))
q("array result", lambda: shgo(lambda x: np.array([(x[0] - .3) ** 2]), [(0, 1)]))
q("all nan", lambda: shgo(lambda x: np.nan, [(0, 1)] * 2))
q("constant", lambda: shgo(lambda x: 1.0, [(0, 1)] * 2))
q("equal bounds", lambda: shgo(lambda x: float(np.sum(x ** 2)), [(1, 1), (-1, 2)]))
for b in ([(None, None)] * 2, [(0, None)] * 2):
    c = []
    q(f"bounds {b[0]}", lambda: shgo(lambda x: float(np.sum((x - 1) ** 2)), b, constraints=NonlinearConstraint(lambda x: (c.append(x.copy()), x[0] + x[1])[1], -np.inf, 1)))
for kw in ({}, {"options": {"jac": True}}, {"minimizer_kwargs": {"method": "trust-constr"}}, {"options": {"minimize_every_iter": False}}, {"options": {"f_min": 0.0}}, {"options": {"maxfev": 20}}, {"options": {"maxtime": 1e-9, "maxiter": 4}}, {"workers": map}):
  for m in ("simplicial", "sobol"):
    n = [0]
    def h(x):
        n[0] += 1; v = float(np.sum((x - .2) ** 2)); return (v, 2 * (x - .2)) if "jac" in kw.get("options", {}) else v
    r = shgo(h, [(-1, 1)] * 2, iters=3, n=None if m == "simplicial" else 16, sampling_method=m, **kw); print("nfev", kw, m, r.nfev, "calls", n[0], "" if r.nfev == n[0] else "WRONG")
