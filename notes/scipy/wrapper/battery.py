import json, sys, warnings
import numpy as np, scipy, scipy.optimize as so
from iminuit import Minuit
from problems import P
last = {}
orig = so.minimize
def cap(*a, **k):
    last["bounds"] = k.get("bounds"); r = orig(*a, **k); last["r"] = r; last["opt"] = k.get("options"); return r
so.minimize = cap
METH = ["Nelder-Mead","Powell","CG","BFGS","Newton-CG","L-BFGS-B","TNC","COBYLA","COBYQA","SLSQP","trust-constr","dogleg","trust-ncg","trust-exact","trust-krylov"]
GRAD = {"CG","BFGS","Newton-CG","L-BFGS-B","TNC","SLSQP","trust-constr","dogleg","trust-ncg","trust-exact","trust-krylov"}
NEEDG = {"Newton-CG","dogleg","trust-ncg","trust-exact","trust-krylov"}
NEEDH = {"dogleg","trust-ncg","trust-exact","trust-krylov"}
HESS = NEEDH | {"Newton-CG","trust-constr"}
HESSP = {"Newton-CG","trust-ncg","trust-krylov","trust-constr"}
BOUND = {"Nelder-Mead","Powell","L-BFGS-B","TNC","COBYLA","COBYQA","SLSQP","trust-constr"}
def make(pr, grad, fix, lim):
    n = dict(f=0, g=0, h=0)
    def f(p): n["f"] += 1; return pr["f"](p)
    def g(p): n["g"] += 1; return pr["g"](p)
    m = Minuit(f, pr["x0"], grad=g if grad else None); m.errordef = pr["up"]; m.print_level = 0
    if lim and pr["limits"]: m.limits = pr["limits"]
    if fix: m.fixed[0] = True
    return m, n
rows = []
for name, pr in P.items():
  for fix in (False, True):
    if fix and name not in ("exp3", "nll3"): continue
    for lim in ((False, True) if pr["limits"] else (False,)):
      ref, _ = make(pr, True, fix, lim); ref.tol = 1e-4; ref.strategy = 2; ref.migrad(); ref.hesse()
      free = ~np.array(ref.fixed)
      mig, nm = make(pr, False, fix, lim); mig.migrad()
      rows.append(dict(problem=name, method="migrad", fix=fix, lim=lim, grad=False, second="", stra=1, nf=nm["f"], valid=mig.valid,
          dist=(mig.fval-ref.fval)/pr["up"], errmax=float(np.max(np.abs(np.array(mig.errors)/np.array(ref.errors)-1)[free])), accurate=mig.accurate, edm=mig.fmin.edm, count_ok=mig.nfcn==nm["f"]))
      for meth in METH:
        if meth == "COBYQA" and not hasattr(so._minimize, "_minimize_cobyqa"): continue
        for grad in (False, True):
          if grad and meth not in GRAD or not grad and meth in NEEDG: continue
          for second in ("", "hess", "hessp"):
            if second == "hess" and meth not in HESS or second == "hessp" and meth not in HESSP or not second and meth in NEEDH: continue
            if second and not grad: continue
            for stra in (0, 1):
              row = dict(problem=name, method=meth, fix=fix, lim=lim, grad=grad, second=second, stra=stra)
              m, n = make(pr, grad, fix, lim); m.strategy = stra
              kw = {}
              def h(p): n["h"] += 1; return pr["h"](p)
              def hp(p, v): n["h"] += 1; return pr["h"](p) @ v
              if second: kw[second] = h if second == "hess" else hp
              last.clear()
              with warnings.catch_warnings(record=True) as w, np.errstate(all="ignore"):
                warnings.simplefilter("always")
                try: m.scipy(method=meth, **kw)
                except Exception as e: row["exc"] = f"{type(e).__name__}: {e}"[:150]
              row["warn"] = sorted({f"{i.category.__name__}: {i.message}"[:120] for i in w})
              row["count_ok"] = (m.nfcn, m.ngrad, m.nhessian) == (n["f"], n["g"], n["h"])
              row["nf"] = n["f"]; row["ng"] = n["g"]; row["nh"] = n["h"]
              r = last.get("r")
              if r is not None:
                row.update(success=bool(r.success), status=int(r.status), message=str(r.message)[:90], nfev=int(r.nfev), keys=sorted(r.keys()))
              if "exc" not in row:
                fm = m.fmin
                row.update(valid=m.valid, limit=fm.has_reached_call_limit, above=fm.is_above_max_edm, edm=fm.edm, goal=fm.edm_goal, accurate=m.accurate, hascov=fm.has_covariance,
                  dist=(pr["f"](np.array(m.values))-ref.fval)/pr["up"], fval_ok=abs(m.fval-pr["f"](np.array(m.values))) < 1e-6*pr["up"],
                  errmax=float(np.max(np.abs(np.array(m.errors)/np.array(ref.errors)-1)[free])))
              rows.append(row)
json.dump(rows, open(sys.argv[1], "w"), default=float)
print(scipy.__version__, len(rows))
