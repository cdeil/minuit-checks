"""Adapters for fides, DFO-LS, Py-BOBYQA, PDFO, Ceres and GALAHAD.

Every solver runs with its default settings. Changed are only the call limit, and where noted an initial
radius that the package would refuse. Calls are counted by the Tap of solvers.py, also for derivatives."""

import json
import logging
import os
import resource
import select
import signal
import time

import numpy as np
from scipy.optimize import Bounds
from scipy.optimize._numdiff import approx_derivative

FIDES = ("fides-BFGS", "fides-SR1", "fides-BFGS-rel", "fides-FX")
PDFO = ("BOBYQA", "LINCOA", "NEWUOA", "UOBYQA")
SCALAR = ("fides-BFGS", "fides-SR1", "fides-BFGS-rel", "Py-BOBYQA", "galahad-trb", *PDFO)
SQUARES = ("fides-FX", "DFO-LS", "ceres", "ceres-qr", "ceres-tight", "galahad-bnls")
NO_LIMITS = ("NEWUOA", "UOBYQA")
MODERN = (*SCALAR, *SQUARES)


def preload(name):
    """Import the package before the fork, so that its time is not part of the fit."""
    import importlib

    for start, module in {"fides": "fides", "DFO": "dfols", "Py-": "pybobyqa", "ceres": "pyceres", "galahad-trb": "galahad.trb", "galahad-bnls": "galahad.bnls"}.items():
        if name.startswith(start):
            importlib.import_module(module)
    if name in PDFO:
        importlib.import_module("pdfo")


def isolated(work, seconds):
    """Run work() in a child process. Compiled code may crash, or never return to the clock of the Tap.
    Returns (result, "") or (None, what happened)."""
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            resource.setrlimit(resource.RLIMIT_CORE, (1, 1))  # the kernel writes no core file, also not through a pipe
            os.close(r)
            null = os.open(os.devnull, os.O_WRONLY)
            os.dup2(null, 1)  # GALAHAD prints warnings, Ceres a stack trace
            os.dup2(null, 2)
            with os.fdopen(w, "w") as f:
                f.write(json.dumps(work()))
        finally:
            os._exit(0)
    os.close(w)
    data, end, late = b"", time.monotonic() + seconds, False
    while True:
        if not select.select([r], [], [], max(end - time.monotonic(), 0))[0]:
            os.kill(pid, signal.SIGKILL)
            late = True
            break
        part = os.read(r, 1 << 20)
        if not part:
            break
        data += part
    os.close(r)
    status = os.waitpid(pid, 0)[1]
    if late:
        return None, f"no answer after {seconds:.0f} s"
    if os.WIFSIGNALED(status):
        return None, f"crash, signal {os.WTERMSIG(status)}"
    return (json.loads(data), "") if data else (None, "crash, no result")


def box(fit):
    n = len(fit.x0)
    return (np.full(n, -np.inf), np.full(n, np.inf)) if fit.lo is None else (np.asarray(fit.lo, float), np.asarray(fit.hi, float))


def gradient(tap, x, f, bounds, step=1e-8):
    """Two-point differences. An absolute step of 1e-8 is what BFGS, L-BFGS-B, SLSQP, CG and TNC of SciPy use,
    step=None is the relative step of trust-constr and least_squares."""
    bounds = np.minimum(bounds[0], x), np.maximum(bounds[1], x)  # a solver may be outside by a rounding error
    return np.atleast_1d(approx_derivative(tap.f, x, method="2-point", abs_step=step, f0=f, bounds=bounds))


def jacobian(tap, x, r, bounds):
    """As in least_squares."""
    bounds = np.minimum(bounds[0], x), np.maximum(bounds[1], x)
    return np.atleast_2d(approx_derivative(tap.r, x, method="2-point", f0=r, bounds=bounds))


def value_and_slope(tap, fit, bounds, step=1e-8):
    def fun(x):
        x = np.array(x, float)
        f = tap.f(x)
        return f, (tap.g(x) if fit.g else gradient(tap, x, f, bounds, step))

    return fun


def residuals_and_slope(tap, fit, bounds):
    def fun(x):
        x = np.array(x, float)
        r = tap.r(x)
        return r, (tap.j(x) if fit.g else jacobian(tap, x, r, bounds))

    return fun


def inverse(h):
    try:
        return np.linalg.inv(h)
    except (np.linalg.LinAlgError, ValueError):
        return None


def run_fides(name, tap, fit, budget):
    import fides

    lo, hi = bounds = box(fit)
    squares = name == "fides-FX"
    update = {"fides-SR1": fides.SR1, "fides-FX": fides.FX}.get(name, fides.BFGS)()
    fun = residuals_and_slope(tap, fit, bounds) if squares else value_and_slope(tap, fit, bounds, None if name.endswith("-rel") else 1e-8)
    o = fides.Optimizer(fun, hi, lo, verbose=logging.CRITICAL, options={"maxiter": budget}, hessian_update=update, resfun=squares)
    _, _, _, h = o.minimize(fit.x0)
    return o.x_min, o.converged, inverse(h if squares else h / 2), f"{int(o.exitflag)} {o.exitflag.name}"


def radius(fit, bounds):
    """Default 0.1 * max(|x0|, 1). The packages refuse limits closer than twice this, then we take half the gap."""
    default = 0.1 * max(np.max(np.abs(fit.x0)), 1.0)
    gap = np.min(bounds[1] - bounds[0]) / 2
    return (None, "") if gap >= default else (gap, " [smaller radius]")


def run_dfo(name, tap, fit, budget):
    np.random.seed(1)
    bounds = None if fit.lo is None else tuple(np.clip(b, -1e20, 1e20) for b in box(fit))
    rho, note = radius(fit, bounds) if bounds else (None, "")
    if name == "DFO-LS":
        import dfols

        s = dfols.solve(tap.r, fit.x0, bounds=bounds, maxfun=budget, rhobeg=rho, do_logging=False)
        j = s.jacobian
    else:
        import pybobyqa

        s = pybobyqa.solve(tap.f, fit.x0, bounds=bounds, maxfun=budget, rhobeg=rho, do_logging=False)
        j = None
    x = fit.x0 if s.x is None else s.x
    return x, s.flag == s.EXIT_SUCCESS, None if j is None else inverse(j.T @ j), f"{s.flag} {s.msg}{note}"


def run_pdfo(name, tap, fit, budget):
    from pdfo import pdfo

    lim = fit.lo is not None
    r = pdfo(tap.f, fit.x0, method=name.lower(), bounds=Bounds(*box(fit)) if lim else None, options={"maxfev": budget})
    return np.atleast_1d(r.x), r.success, None, f"{r.status} {r.message}"


def run_ceres(name, tap, fit, budget):
    import pyceres

    lo, hi = bounds = box(fit)
    with np.errstate(all="ignore"):
        m = len(fit.r(fit.x0))  # only the number of residuals, not counted
    n = len(fit.x0)
    stopped = []

    class Cost(pyceres.CostFunction):
        def __init__(self):
            super().__init__()
            self.set_num_residuals(m)
            self.set_parameter_block_sizes([n])

        def Evaluate(self, parameters, residuals, jacobians):  # noqa: N802
            if stopped:
                return False
            try:  # no exception may pass through the C++ code
                x = np.array(parameters[0], float)
                r = tap.r(x)
                residuals[:] = r
                if jacobians is not None and jacobians[0] is not None:
                    jacobians[0][:] = (tap.j(x) if fit.g else jacobian(tap, x, r, bounds)).ravel()
            except Exception as e:  # noqa: BLE001
                stopped.append(e)
                return False
            return True

    x = np.array(fit.x0, float)
    problem = pyceres.Problem()
    problem.add_residual_block(Cost(), None, [x])
    for i in range(n):
        if np.isfinite(lo[i]):
            problem.set_parameter_lower_bound(x, i, lo[i])
        if np.isfinite(hi[i]):
            problem.set_parameter_upper_bound(x, i, hi[i])
    options, summary = pyceres.SolverOptions(), pyceres.SolverSummary()
    options.max_num_iterations = budget
    options.num_threads = 1
    options.logging_type = pyceres.LoggingType.SILENT
    if name == "ceres-tight":
        options.function_tolerance = 1e-8  # as least_squares; the default is 1e-6
    if name != "ceres":
        options.linear_solver_type = pyceres.LinearSolverType.DENSE_QR
    pyceres.solve(options, problem, summary)
    if stopped:
        raise stopped[0]
    t = summary.termination_type
    return x, t == pyceres.TerminationType.CONVERGENCE, None, f"{t.name}: {summary.message}"


def run_galahad(name, tap, fit, budget):
    import importlib

    kind = name.split("-")[1]
    g = importlib.import_module(f"galahad.{kind}")
    lo, hi = bounds = box(fit)
    n, x0, last, stopped = len(fit.x0), np.array(fit.x0, float), {}, []

    def safe(fun, size):
        """GALAHAD goes on after an exception in a function. So keep the first one, and answer NaN from then on."""

        def wrapped(x):
            if not stopped:
                try:
                    return fun(np.array(x, float))
                except Exception as e:  # noqa: BLE001
                    stopped.append(e)
            return np.nan if size is None else np.full(size, np.nan)

        return wrapped

    def f(x):
        last["x"], last["f"] = x, tap.f(x)
        return last["f"]

    def r(x):
        last["x"], last["f"] = x, tap.r(x)
        return last["f"]

    def known(x, fun):  # the value at this point, without a second call if it was the last one
        return last["f"] if "x" in last and np.array_equal(last["x"], x) else fun(x)

    def slope(x):
        return tap.g(x) if fit.g else gradient(tap, x, known(x, f), bounds)

    def jac(x):
        return np.ascontiguousarray(tap.j(x) if fit.g else jacobian(tap, x, known(x, r), bounds)).ravel()

    o = g.initialize()
    o["maxit"] = budget
    o["alive_unit"] = -1  # else parallel runs in one folder stop each other (status -82) through the file ALIVE.d
    try:
        if kind == "trb":
            # the default model needs exact second derivatives. 5 is limited-memory BFGS. 4, a dense secant matrix, crashes
            o["model"], o["hessian_available"] = int(os.environ.get("TRB_MODEL", 5)), False
            o["norm"] = int(os.environ.get("TRB_NORM", 1))
            g.load(n, "dense", n * (n + 1) // 2, None, None, None, options=o)
            x, _ = g.solve(n, n * (n + 1) // 2, lo, hi, x0, safe(f, None), safe(slope, n), lambda x: np.zeros(n * (n + 1) // 2))
        else:
            with np.errstate(all="ignore"):
                m = len(fit.r(fit.x0))
            o["jacobian_available"] = 2
            linear = o["blls_options"]["sbls_options"]  # dense solvers, as in the example of the package
            linear["symmetric_linear_solver"], linear["definite_linear_solver"] = "sytr", "potr"
            g.load(n, m, "dense", n * m, None, None, 0, None, o)
            x = g.solve(n, m, lo, hi, x0, safe(r, m), n * m, safe(jac, n * m), np.ones(m))[0]
        s = g.information()["status"]
    finally:
        g.terminate()
    if stopped:
        raise stopped[0]
    return x, s == 0, None, f"{s}"


def call(name, tap, fit, budget):
    if name in FIDES:
        return run_fides(name, tap, fit, budget)
    if name in ("DFO-LS", "Py-BOBYQA"):
        return run_dfo(name, tap, fit, budget)
    if name in PDFO:
        return run_pdfo(name, tap, fit, budget)
    return (run_ceres if name.startswith("ceres") else run_galahad)(name, tap, fit, budget)
