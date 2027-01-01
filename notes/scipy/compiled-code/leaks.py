"""Call every compiled solver many times and measure the heap in use per call,
also when the callback raises or returns nonsense and when the input is refused.

    PYTHONMALLOC=malloc python leaks.py [calls]      (glibc, normal build)
    run.sh <dir> <name> leaks.py [calls]             (sanitizer build)
A second argument selects the cases by a part of their name. A growth of a few bytes per
call that gets smaller with more calls is the allocator, not a leak.
"""
import ctypes
import gc
import sys
import warnings

import numpy as np
import scipy
from scipy import optimize as o
from scipy.optimize._trlib import TRLIBQuadraticSubproblem

warnings.simplefilter("ignore")
lib = ctypes.CDLL(None)
try:
    heap = lib.__sanitizer_get_current_allocated_bytes
    heap.restype = ctypes.c_size_t
except AttributeError:
    class Info(ctypes.Structure):
        _fields_ = [(k, ctypes.c_size_t) for k in "arena ordblks smblks hblks hblkhd usmblks fsmblks uordblks fordblks keepcost".split()]
    lib.mallinfo2.restype = Info

    def heap():
        i = lib.mallinfo2()
        return i.uordblks + i.hblkhd

N = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
T = np.array([1.0, 2.0])


class Boom(Exception):
    pass


def maker(mode, good):
    """A callback that works, or fails at the third call in the given way."""
    def make():
        n = [0]

        def f(x, *a):
            n[0] += 1
            if n[0] >= 3 and mode != "ok":
                if mode == "raise":
                    raise Boom
                return {"none": None, "text": "a", "shape": np.zeros(7), "object": np.array([None, 1], dtype=object), "complex": 1j,
                        "ragged": [1, [2, 3]]}[mode]
            return good(x)
        return f
    return make


def val(x):
    x = np.asarray(x)
    return float(((x - T[: x.size]) ** 2).sum())


grad = lambda x: 2 * (x - T)
res = lambda x: np.r_[x - T, 0.1 * x[0] * x[1]]
jres = lambda x: np.array([[1.0, 0], [0, 1.0], [0.1 * x[1], 0.1 * x[0]]])
x0 = np.zeros(2)
B = [(-3.0, 3.0)] * 2
CON = dict(type="eq", fun=lambda x: x[0] + x[1] - 1)


def scalar(method, **k):
    return lambda f: o.minimize(f, x0, method=method, **k)


SOLVERS = {
    "L-BFGS-B": (val, scalar("L-BFGS-B", bounds=B)), "SLSQP": (val, scalar("SLSQP", constraints=CON)), "TNC": (val, scalar("TNC", bounds=B)),
    "trust-krylov": (val, scalar("trust-krylov", jac=grad, hess=lambda x: 2 * np.eye(2))), "COBYLA": (val, scalar("COBYLA", options=dict(maxiter=20))),
    "direct": (val, lambda f: o.direct(f, B, maxfun=30)), "biteopt": (val, lambda f: o.biteopt(f, B, maxfun=20)) if hasattr(o, "biteopt") else None,
    "leastsq": (res, lambda f: o.leastsq(f, x0, full_output=True)), "leastsq Dfun": (res, lambda f: o.leastsq(f, x0, Dfun=jres)),
    "fsolve": (grad, lambda f: o.fsolve(f, x0, full_output=True)), "fsolve fprime": (grad, lambda f: o.fsolve(f, x0, fprime=lambda x: 2 * np.eye(2))),
    "brentq": (lambda x: x - 1, lambda f: o.brentq(f, -3, 5, args=(1, 2))), "ridder": (lambda x: x**3 - 1, lambda f: o.ridder(f, -3, 5)),
    "brenth": (lambda x: x**3 - 1, lambda f: o.brenth(f, -3, 5, full_output=True)), "bisect": (lambda x: x - 1.1, lambda f: o.bisect(f, -3, 5)),
}
GRADS = {
    "L-BFGS-B jac": (grad, lambda g: o.minimize(val, x0, jac=g, method="L-BFGS-B")), "SLSQP jac": (grad, lambda g: o.minimize(val, x0, jac=g, method="SLSQP")),
    "TNC jac": (grad, lambda g: o.minimize(val, x0, jac=g, method="TNC")), "leastsq Dfun only": (jres, lambda g: o.leastsq(res, x0, Dfun=g)),
    "fsolve fprime only": (lambda x: 2 * np.eye(2), lambda g: o.fsolve(grad, x0, fprime=g)),
    "trust-krylov hess": (lambda x: 2 * np.eye(2), lambda h: o.minimize(val, x0, jac=grad, hess=h, method="trust-krylov")),
}
CALLBACKS = {
    "direct callback": (lambda x: None, lambda c: o.direct(val, B, maxfun=100, callback=c)), "TNC callback": (lambda x: None, lambda c: o.minimize(val, x0, method="TNC", callback=c)),
    "L-BFGS-B callback": (lambda x: None, lambda c: o.minimize(lambda x: val(x) ** 2 + x[0] ** 4, x0, method="L-BFGS-B", callback=c)),
}
C = np.random.default_rng(0).random((5, 4))
TIGHT = {
    "lsap": lambda: o.linear_sum_assignment(C, maximize=True), "lsap nan": lambda: o.linear_sum_assignment(np.full((3, 3), np.nan)),
    "lsap 1-D": lambda: o.linear_sum_assignment([1.0]), "lsap infeasible": lambda: o.linear_sum_assignment(np.full((3, 3), np.inf)),
    "nnls": lambda: o.nnls(C, np.ones(5)), "nnls maxiter": lambda: o.nnls(C, np.ones(5), maxiter=1), "isotonic": lambda: o.isotonic_regression([3.0, 1, 2], weights=[1, 2, 3]),
    "linprog rs": lambda: o.linprog([1, 1], A_ub=[[-1, -2]], b_ub=[-1], method="revised simplex"),
    "lsq_linear": lambda: o.lsq_linear(C, np.ones(5), (-1, 1)), "least_squares": lambda: o.least_squares(res, x0, bounds=(-3, 3)),
    "leastsq bad diag": lambda: o.leastsq(res, x0, diag="a"), "leastsq bad args": lambda: o._minpack._lmdif(res, x0, [1]),
    "leastsq no function": lambda: o._minpack._lmdif(3, x0), "leastsq 2-D x0": lambda: o._minpack._lmdif(res, np.zeros((2, 2))),
    "fsolve no function": lambda: o._minpack._hybrj(3, 4, x0), "fsolve maxfev<0": lambda: o.fsolve(grad, x0, xtol=-1.0), "leastsq x0 text": lambda: o._minpack._lmder(res, jres, "a"),
    "brentq sign": lambda: o.brentq(lambda x: 1.0, 0, 1), "brentq maxiter": lambda: o.brentq(lambda x: x**3 - 0.3, -1, 1, maxiter=2),
    "TNC no function": lambda: o._tnc.moduleTNC.tnc_minimize(3, x0, x0, x0, x0, x0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    "trlib object": lambda: TRLIBQuadraticSubproblem(x0, val, grad, lambda x: 2 * np.eye(2), None).solve(1.0),
    "group_columns": lambda: o._numdiff.group_columns(np.eye(5)),
}
cases = {}
for group, modes in ((SOLVERS, ("ok", "raise", "none", "text", "shape", "object", "complex", "ragged")), (GRADS, ("raise", "none", "shape", "object")), (CALLBACKS, ("ok", "raise"))):
    for name, entry in group.items():
        for mode in modes if entry else ():
            cases[f"{name} [{mode}]"] = (lambda run=entry[1], make=maker(mode, entry[0]): run(make()))
cases.update(TIGHT)

print("scipy", scipy.__version__, "calls", N)
if len(sys.argv) > 2:
    cases = {k: v for k, v in cases.items() if sys.argv[2] in k}
quiet = 0
for name, call in cases.items():
    error = "-"

    def loop(n):
        global error
        for _ in range(n):
            try:
                call()
            except Exception as e:
                error = type(e).__name__
    loop(N // 5)
    gc.collect()
    a = heap()
    loop(N)
    gc.collect()
    b = heap()
    loop(N)
    gc.collect()
    c = heap()
    first, second = (b - a) / N, (c - b) / N
    if min(first, second) > 1.5:
        print(f"LEAK {name:32s} {first:8.1f} {second:8.1f} bytes per call, ends with {error}", flush=True)
    else:
        quiet += 1
print(quiet, "of", len(cases), "cases do not grow")
