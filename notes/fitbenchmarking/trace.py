import sys, glob, numpy as np
from iminuit import Minuit
from iminuit.cost import LeastSquares
from scipy.optimize import least_squares
from fitbenchmarking.parsing.parser_factory import parse_problem_file
from fitbenchmarking.utils.options import Options
np.seterr(all="ignore")
f, start, what = sys.argv[1], int(sys.argv[2])-1, sys.argv[3]
p = parse_problem_file(f, Options())[0]; p.correct_data()
x0 = np.array(list(p.starting_values[start].values()), float)
res = lambda q: np.ravel((p.data_y - p.eval_model(q)) / p.data_e)
log = []
def fcn(q):
    v = float(res(q) @ res(q)); log.append((v, np.array(q))); return v
def show(log, k=14):
    b = np.inf; n = 0
    for i, (v, q) in enumerate(log):
        if v < b * (0.9 if i > 5 else 1) or i == 0:
            n += 1
            if n < k or i > len(log) - 30: print(f"  call {i+1:5d} cost {v:.6g}", np.array2string(q, precision=5, max_line_width=200))
            b = min(b, v)
    print("  calls", len(log), "best", min(v for v, q in log))
def steps(m):
    s = 0.1 * np.abs(x0); s[s == 0] = 0.1; m.errors = s
if "m" in what:
    for st in (0, 1, 2):
        log.clear(); m = Minuit(fcn, x0); m.strategy = st; m.tol = 1e-7; steps(m); m.migrad(); fm = m.fmin
        print(f"MIGRAD strategy {st} valid {m.valid} cost {m.fval:.8g} edm {fm.edm:.2g} goal {fm.edm_goal:.2g} limit {fm.has_reached_call_limit} above {fm.is_above_max_edm} posdef {fm.has_posdef_covar} madeposdef {fm.has_made_posdef_covar}"); show(log) if st == 1 else print("  calls", len(log))
        print("   end", np.array(m.values)); J = None
if "f" in what:
    log.clear(); c = LeastSquares(np.arange(len(p.data_y)*1.), np.zeros(len(p.data_y)), np.ones(len(p.data_y)), lambda _, *q: (lambda r: (log.append((float(r@r), np.array(q))), r)[1])(res(q)), name=[f"p{i}" for i in range(len(x0))])
    m = Minuit(c, *x0); m.tol = 1e-7; steps(m); m.fumili(); print("FUMILI valid", m.valid, m.fval, "edm", m.fmin.edm); show(log); print("   end", np.array(m.values))
if "s" in what:
    for meth, kw in (("lm", {}), ("trf", {}), ("trf", dict(x_scale="jac")), ("lm", dict(x_scale="jac"))):
        log.clear(); r = least_squares(lambda q: (lambda r: (log.append((float(r@r), np.array(q))), r)[1])(res(q)), x0, method=meth, max_nfev=5000, **kw)
        print("least_squares", meth, kw, r.status, 2*r.cost, "nfev", r.nfev, "calls", len(log)); show(log) if meth == "lm" and not kw else None; print("   end", r.x)
if "h" in what:
    from scipy.optimize._numdiff import approx_derivative
    m = Minuit(fcn, x0); J = approx_derivative(res, r.x if "s" in what else x0, method="3-point"); u, s, v = np.linalg.svd(J / np.linalg.norm(J, axis=0)); print("condition of scaled J at the end", s[0]/s[-1], "unscaled", np.linalg.cond(J))
