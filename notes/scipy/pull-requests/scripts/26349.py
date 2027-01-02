# HiGHS options through linprog and milp: which ones can be set? Each option gets its default value.
import warnings, os, sys, tempfile, collections, numpy as np, scipy
from scipy.optimize import linprog, milp, LinearConstraint
os.chdir(tempfile.mkdtemp())
warnings.simplefilter("ignore")
print("scipy", scipy.__version__)
import scipy.optimize._highspy._core as h
from scipy.optimize._highspy import _highs_options as ho
types = list(ho.HighsOptionsManager().get_highs_options_records()); hi = h._Highs()
A = [[5, 6, 3, 4, 4, 5]]; c = -np.array([10., 13, 7, 8, 9, 11])
res = collections.defaultdict(list)
for n in sorted(types):
    try: v = hi.getOptionValue(n)
    except Exception: v = None
    if isinstance(v, tuple): v = v[1]
    if n in ("presolve", "parallel"): v = True
    for fn in ("linprog", "milp"):
        try:
            r = (linprog(c, A_ub=A, b_ub=[14], bounds=(0, 1), integrality=[1] * 6, options={n: v}) if fn == "linprog"
                 else milp(c, constraints=LinearConstraint(A, -np.inf, 14), integrality=1, bounds=(0, 1), options={n: v}))
            k = "ok" if r.status == 0 and abs(r.fun + 31) < 1e-6 else f"status {r.status}"
        except Exception as e: k = type(e).__name__
        res[fn, k].append(n)
print("options", len(types), "attributes", sum(hasattr(h.HighsOptions(), n) for n in types))
for k, v in sorted(res.items()): print(k, len(v), "" if k[1] == "ok" else v if len(v) < 8 else "")
for n in ("log_file",):
    for d in (False, True):
        milp(c, constraints=LinearConstraint(A, -np.inf, 14), integrality=1, bounds=(0, 1), options={n: f"m{d}.log", "disp": d}); linprog(c, A_ub=A, b_ub=[14], options={n: f"l{d}.log", "disp": d})
print("log files", {f: os.path.getsize(f) for f in os.listdir() if f.endswith(".log")})
