# shgo with equality constraint and the four constrained local methods (gh-16260 problem), and a linear inequality
import warnings, numpy as np, scipy
from scipy.optimize import shgo
warnings.simplefilter("ignore"); print("scipy", scipy.__version__)
eq = {"type": "eq", "fun": lambda x: np.sum(x) - 1}; iq = {"type": "ineq", "fun": lambda x: 1 - np.sum(x)}
for name, f, con, ref in (("eq  -prod(x), sum(x)=1", lambda x: -np.prod(x), eq, -1 / 256), ("ineq -sum(x^2)+x0, sum(x)<=1", lambda x: x[0] - np.sum(x ** 2), iq, -1)):
    print(name, "best", ref)
    for m in ("SLSQP", "COBYLA", "COBYQA", "trust-constr"):
        for s in ("simplicial", "sobol"):
            try:
                r = shgo(f, [(0, 1)] * 4, constraints=con, minimizer_kwargs={"method": m}, options={"local_iter": 3}, sampling_method=s)
                print(f"  {m:12s} {s:10s} success {r.success} fun {r.fun if r.fun is None else round(float(r.fun), 6)} sum {None if r.x is None else round(float(np.sum(r.x)), 5)} x {None if r.x is None else np.round(r.x, 3)}")
            except Exception as e: print("  ", m, s, type(e).__name__, str(e)[:80])
