"""Compare every call counter of iminuit with the calls that the cost function counted.

matrix.py FILE writes one TSV row per operation, matrix.py --summary FILE prints the tables.
"""

import csv
import itertools
import sys
import warnings
from collections import defaultdict

import numpy as np
from iminuit import Minuit, __version__

HEAD = ("op objective deriv strategy limits fixed ncall fcn grad g2 hess nan_value nan_grad "
        "m_nfcn m_ngrad m_ng2 m_nhessian fm_nfcn fm_ngrad fm_ng2 fm_nhessian me_nfcn valid limit_flag note").split()


class Cost:
    errordef = 1

    def __init__(self, kind, npar):
        self.kind = kind
        self.npar = npar
        self.n = defaultdict(int)
        self.stop = np.inf

    def value(self, x):
        x = np.asarray(x, dtype=float)
        c = 0.3 * (1 + np.arange(len(x)))
        d = x - c
        w = 1 + np.arange(len(x))
        match self.kind:
            case "quadratic" | "nan-grad":
                return np.sum(w * d**2) + 0.8 * np.sum(d[1:] * d[:-1])
            case "rosenbrock":
                return np.sum((1 - x) ** 2) + 100 * np.sum((x[1:] - x[:-1] ** 2) ** 2)
            case "flat":
                return np.sum(d[:-1] ** 2)
            case "log-nan":
                with np.errstate(all="ignore"):
                    return 2 * np.sum(x - 3 * np.log(x))
            case "two-wells":
                return np.sum(3 * (x**2 - 1) ** 2 + 0.4 * x)
            case "infinite":
                return np.inf if np.any(x > 1.2) else np.sum(d**2)
            case "rounded":
                return np.round(np.sum(d**2), 3)
            case "kinks":
                return np.sum(np.abs(d))

    def __call__(self, x):
        self.n["fcn"] += 1
        if self.n["fcn"] > self.stop:
            # MIGRAD of ROOT 6.42 can repeat forever if the gradient is NaN
            raise RuntimeError("endless loop")
        r = self.value(x)
        self.n["nan_value"] += bool(np.isnan(r))
        return float(r)

    def _diff(self, f, x, h):
        x = np.asarray(x, dtype=float)
        r = []
        for i in range(len(x)):
            e = np.zeros(len(x))
            e[i] = h
            r.append((np.asarray(f(x + e)) - f(x - e)) / (2 * h))
        return np.array(r)

    def d1(self, x):
        self.n["grad"] += 1
        r = self._diff(self.value, x, 1e-5)
        if self.kind == "nan-grad" and x[0] > 0.4:
            r[:] = np.nan
        self.n["nan_grad"] += bool(np.any(np.isnan(r)))
        return r

    def d2(self, x):
        self.n["g2"] += 1
        return np.diag(self._diff(lambda y: self._diff(self.value, y, 1e-4), x, 1e-4))

    def d3(self, x):
        self.n["hess"] += 1
        h = self._diff(lambda y: self._diff(self.value, y, 1e-4), x, 1e-4)
        return 0.5 * (h + h.T)


KEYS = ("fcn", "grad", "g2", "hess")
SCIPY = ("BFGS", "L-BFGS-B", "Nelder-Mead", "Powell", "CG", "TNC", "COBYLA", "SLSQP", "trust-constr", "Newton-CG", "trust-ncg", "dogleg")


def make(kind, deriv, strategy, limits, fixed):
    cost = Cost(kind, 3)
    start = {"log-nan": 0.5, "two-wells": 0.8, "infinite": 1.0}.get(kind, 0.9)
    kw = {}
    if deriv != "none":
        kw["grad"] = cost.d1
    if deriv in ("grad+g2", "all"):
        kw["g2"] = cost.d2
    if deriv in ("grad+hess", "all"):
        kw["hessian"] = cost.d3
    m = Minuit(cost, [start] * 3, **kw)
    m.strategy = strategy
    m.errors = 0.2
    if limits == "two-sided":
        m.limits = (0.01, 10)
    elif limits == "at-limit":
        m.limits = [(0.05, start), (0.05, start), (0.05, start)]
    elif limits == "lower":
        m.limits = (0.01, None)
    if fixed == "first":
        m.fixed[0] = True
    elif fixed == "all":
        m.fixed = True
    return cost, m


def operations(m, cost, ncall):
    free = [i for i in range(3) if not m.fixed[i]]
    yield "migrad", lambda: m.migrad(ncall=ncall)
    yield "migrad again", lambda: m.migrad(ncall=ncall)
    yield "hesse", lambda: m.hesse(ncall=ncall)
    yield "minos", lambda: m.minos(ncall=ncall)
    if ncall is None:
        yield "mnprofile", lambda: m.mnprofile(free[0] if free else 0, size=4, bound=(0.2, 0.8))
        yield "profile", lambda: m.profile(0, size=4, bound=(0.2, 0.8))
        yield "contour", lambda: m.contour(0, 1, size=4, bound=((0.2, 0.8), (0.2, 0.8)))
        if len(free) > 1:
            yield "mncontour", lambda: m.mncontour(free[0], free[1], size=8)
            yield "mncontour experimental", lambda: m.mncontour(free[0], free[1], size=6, experimental=True)
            yield "draw_mncontour", lambda: m.draw_mncontour(free[0], free[1], size=8, cl=(0.68, 0.9))
            yield "draw_mnmatrix", lambda: m.draw_mnmatrix(size=8)
        yield "draw_profile", lambda: m.draw_profile(0, size=4, bound=(0.2, 0.8))
        yield "draw_mnprofile", lambda: m.draw_mnprofile(free[0] if free else 0, size=4, bound=(0.2, 0.8))
        yield "draw_contour", lambda: m.draw_contour(0, 1, size=4, bound=((0.2, 0.8), (0.2, 0.8)))
    yield "simplex", lambda: m.simplex(ncall=ncall)
    yield "hesse after simplex", lambda: m.hesse(ncall=ncall)
    yield "scan", lambda: m.scan(ncall=ncall or 60)
    # SLSQP aborts the process in LAPACK if there is no free parameter
    for method in SCIPY if free else ():
        def run(method=method):
            kw = {}
            if method in ("Newton-CG", "trust-ncg", "dogleg"):
                kw["hess"] = cost.d3
            m.reset()
            cost.n.clear()
            cost.stop = 20_000
            m.scipy(method=method, ncall=ncall, **kw)
        yield f"scipy {method}", run
    yield "reset, hesse", lambda: (m.reset(), cost.n.clear(), setattr(cost, "stop", 20_000), m.hesse(ncall=ncall))


def main():
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    warnings.simplefilter("ignore")
    # draw_mnmatrix prints a progress bar to stdout
    out = csv.writer(open(sys.argv[1], "w", buffering=1), delimiter="\t")
    out.writerow(HEAD)
    kinds = ("quadratic", "rosenbrock", "flat", "log-nan", "two-wells", "infinite", "rounded", "kinks", "nan-grad")
    for kind, deriv, strategy, limits, fixed, ncall in itertools.product(
        kinds, ("none", "grad", "grad+g2", "grad+hess", "all"), (0, 1, 2),
        ("none", "two-sided", "at-limit", "lower"), ("none", "first", "all"), (None, 1, 40)):
        if kind == "nan-grad" and deriv == "none":
            continue
        cost, m = make(kind, deriv, strategy, limits, fixed)
        for op, run in operations(m, cost, ncall):
            before = dict(cost.n)
            m_before = m.nfcn
            note = ""
            cost.stop = cost.n["fcn"] + 20_000
            try:
                run()
            except Exception as e:
                note = f"{type(e).__name__}: {str(e).splitlines()[0][:60]}" if str(e) else type(e).__name__
            plt.close("all")
            if op.startswith("scipy") or op.startswith("reset"):
                before, m_before = {}, 0
            c = [cost.n[k] - before.get(k, 0) for k in (*KEYS, "nan_value", "nan_grad")]
            total = [cost.n[k] for k in KEYS]
            now = [m.nfcn, m.ngrad, m.ng2, m.nhessian]
            fm = m.fmin
            fmv = [fm.nfcn, fm.ngrad, fm.ng2, fm.nhessian] if fm else [""] * 4
            me = sum(e.nfcn for e in m.merrors.values()) if op == "minos" and not note else ""
            out.writerow([op, kind, deriv, strategy, limits, fixed, ncall, *c,
                          *(a - b for a, b in zip(now, total)),
                          *(a - b if fm else "" for a, b in zip(fmv, total)), me,
                          m.valid, fm.has_reached_call_limit if fm else "", note])


def summary(path):
    ops = {}
    with open(path) as f:
        for r in csv.DictReader(f, delimiter="\t"):
            o = ops.setdefault(r["op"], defaultdict(int))
            o["n"] += 1
            for k in ("nfcn", "ngrad", "ng2", "nhessian"):
                o["m_" + k] += r["m_" + k] != "0"
                o["fm_" + k] += r["fm_" + k] not in ("0", "")
            o["me"] += r["me_nfcn"] not in ("", r["fcn"])
            o["error"] += bool(r["note"])
            if r["ncall"] == "40":
                o["max"] = max(o["max"], int(r["fcn"]))
                over = int(r["fcn"]) > 40
                o["over"] += over
                o["silent"] += over and r["limit_flag"] != "True" and r["valid"] == "True"
    print("| Operation | Runs | nfcn | ngrad | ng2 | nhessian | fmin.nfcn | fmin.ngrad | MError.nfcn | raised | most calls at ncall=40 | runs over 40 | of these silent and valid |")
    print("|---" + "|---:" * 12 + "|")
    for op, o in ops.items():
        print(f"| {op} | " + " | ".join(str(o[k]) for k in ("n", "m_nfcn", "m_ngrad", "m_ng2", "m_nhessian", "fm_nfcn", "fm_ngrad", "me", "error", "max", "over", "silent")) + " |")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--summary":
        summary(sys.argv[2])
    else:
        print(__version__, file=sys.stderr)
        main()
