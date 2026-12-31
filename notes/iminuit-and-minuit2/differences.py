"""Differences between iminuit and Minuit2, one small example each."""
import warnings, copy
import numpy as np
from iminuit import Minuit
from iminuit._core import MnScan, MnStrategy, MnMigrad, FunctionMinimum
from iminuit.util import IMinuitWarning
warnings.simplefilter("ignore")
def head(s): print("\n##", s)

def rosen(x, y): return (1 - x) ** 2 + 100 * (y - x * x) ** 2
def corr(x, y): return 50 * (x - y) ** 2 + (x + y - 4) ** 2

head("1 scan: MnScan coordinate-wise vs grid")
m = Minuit(corr, 0, 0); m.limits = (-5, 5); 
fm = MnScan(m._fcn, m._last_state, MnStrategy(1))(0, 0.1)
print("MnScan", [p.value for p in fm.state], "fval", fm.fval, "edm", fm.edm, "valid", fm.is_valid, "calls", m.nfcn)
m.reset(); m.scan(ncall=m.nfcn or 90)
print("iminuit.scan same budget", list(m.values), m.fval, "edm", m.fmin.edm, "valid", m.valid, "calls", m.nfcn)
m.reset(); m.scan(ncall=2000); print("iminuit.scan 2000", list(m.values), m.fval, "valid", m.valid)

head("1b MnScan ncall/tol ignored; ")
m = Minuit(corr, 0, 0); m.limits = (-5, 5)
MnScan(m._fcn, m._last_state, MnStrategy(1))(5, 0.1); print("MnScan maxfcn=5 made", m.nfcn)

head("2 storage_level knob")
for lvl in (0, 1):
    m = Minuit(rosen, -1, 2); m.strategy.storage_level = lvl; m.migrad(iterate=1)
    st = m._fmin._src.__getstate__()
    print(lvl, [type(s).__name__ for s in st], "states", [len(s) for s in st if isinstance(s, (list, tuple))])

head("3 counters")
m = Minuit(rosen, -1, 2); m.migrad(); print("migrad", m.nfcn, m.fmin.nfcn)
m.migrad(); print("migrad again: Minuit.nfcn", m.nfcn, "FMin.nfcn", m.fmin.nfcn)
m.hesse(); print("hesse", m.nfcn, m.fmin.nfcn)
m.minos(); print("minos", m.nfcn, m.fmin.nfcn, "MError.nfcn", [e.nfcn for e in m.merrors.values()])
m.mncontour("x", "y", size=10); print("mncontour", m.nfcn, "fmin", m.fmin.nfcn)
m.profile("x"); print("profile", m.nfcn, "fmin", m.fmin.nfcn)
print("states nfcn C++", m.fmin._src.state.__getstate__()[5])
m.fcn((1., 2.)); print("m.fcn() also counts", m.nfcn)

head("4 global correlation internal vs external")
def quad(a, b, c):
    r = np.array([a - 1, b - 2, c - 3]); H = np.array([[2, 1, .8], [1, 2, .7], [.8, .7, 1.]]); return r @ H @ r
m = Minuit(quad, 0.9, 1.8, 2.5); m.limits["a"] = (0, 1.5); m.limits["b"] = (0, None); m.migrad(); m.hesse()
C = np.array(m.covariance); g = np.sqrt(1 - 1 / (np.diag(C) * np.diag(np.linalg.inv(C))))
print("Minuit2", m._last_state.globalcc, "\nfrom external covariance", g)

head("5 errors vs sqrt(diag cov) near a limit")
m = Minuit(lambda a: (a - 0.05) ** 2, 1); m.limits = (0, 10); m.migrad(); m.hesse()
print("error", m.errors[0], "sqrt cov", m.covariance[0, 0] ** .5, "exact 1")

head("6 results after editing state")
m = Minuit(rosen, -1, 2); m.migrad(); m.values["x"] = 50
print("valid", m.valid, "fval", m.fval, "values", list(m.values), "cov is", m.covariance is not None)
m.errors["x"] = 7; print("errors", list(m.errors), "sqrt cov", np.diag(np.array(m.covariance)) ** .5)

head("7 errors as step size after a fit: does it change the seed?")
for e in (None, 1e-3, 10):
    m = Minuit(rosen, -1, 2); m.migrad(); n = m.nfcn; m.values = (-1, 2)
    if e: m.errors = (e, e)
    m.migrad(); print("errors", e, "calls", m.nfcn - n)
m = Minuit(rosen, -1, 2); 
m.migrad(); print("fresh", m.nfcn)
for e in (1e-3, 10):
    m = Minuit(rosen, -1, 2); m.errors = (e, e); m.migrad(); print("fresh errors", e, m.nfcn)

head("8 strategy 3")
m = Minuit(rosen, -1, 2)
try: m.strategy = 3
except Exception as ex: print("setter", type(ex).__name__, ex)
s = MnStrategy(3); print("MnStrategy(3) accepted by constructor:", s.strategy)
m._strategy = s; m.migrad(); print("works", m.valid, m.nfcn)

head("9 default confidence level, minos vs mncontour")
from iminuit.minuit import _cl_to_errordef
print("minos", _cl_to_errordef(None, 1, 1.0), " mncontour", _cl_to_errordef(None, 2, 0.68), " cl=1:", _cl_to_errordef(1, 2, .68))

head("10 failed MINOS side")
m = Minuit(lambda x, y: (x**2 - 1) ** 2 + 0.3 * x + y**2, x=1, y=0); m.migrad(); m.minos(cl=2)
e = m.merrors["x"]; print(e.lower, e.lower_valid, e.lower_new_min, "hesse error", m.errors["x"]); print("min doc 'function value at the new minimum':", e.min, "x", m.values["x"])

head("11 covariance with fixed parameter")
m = Minuit(quad, 1, 2, 3); m.fixed["b"] = True; m.migrad(); print(np.array(m.covariance)); print("C++ rows", m._last_state.covariance.to_numpy().shape)
print("error of the fixed parameter", m.errors["b"], " cov", m.covariance["b", "b"])

head("12 all fixed / hesse")
m = Minuit(quad, 1, 2, 3); m.fixed = True; m.migrad(); print("migrad", m.valid, m.nfcn); 
try: m.scan()
except Exception as ex: print("scan", ex)

head("13 strategy after retries")
m = Minuit(lambda x: np.sum((x[:-1] - 1) ** 2), np.zeros(5)); m.migrad(); print("valid", m.valid, "calls", m.nfcn, "algorithm", m.fmin.algorithm)
m = Minuit(lambda x: np.sum((x[:-1] - 1) ** 2), np.zeros(5)); m.migrad(iterate=1); print("iterate=1", m.valid, "calls", m.nfcn)

head("14 tol in minos / mncontour / mnprofile")
def f3(x, y, z): return rosen(x, y) + (z - x * y) ** 2 + 0.1 * z ** 4
for tol in (0.1, 1e-4, 10):
    m = Minuit(f3, -1, 2, 0); m.migrad(); m.tol = tol; n = m.nfcn; m.minos("x"); a = m.nfcn - n; c0 = m.merrors["x"].upper
    n = m.nfcn; m.mncontour("x", "y", size=20); b = m.nfcn - n; n = m.nfcn; m.mnprofile("x"); c = m.nfcn - n
    print("tol", tol, "minos calls", a, "upper", c0, "mncontour calls", b, "mnprofile", c)

head("15 EDM goal")
m = Minuit(rosen, -1, 2); m.migrad(); print("goal", m.fmin.edm_goal); m.simplex(); print("simplex goal", m.fmin.edm_goal)
m.tol = 0; m.migrad(); print("tol 0", m.fmin.edm_goal)
