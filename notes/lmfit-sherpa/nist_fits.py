"""The 27 NIST regressions from both published starts, with the defaults of each package.

Residuals are scaled to chi2 = degrees of freedom. A fit is right if it reports
success and ends within 0.01 of the certified value. Run with the path of the
folder fit-cases of this repository.
"""

import json
import logging
import sys
import warnings

import numpy as np

sys.path.insert(0, sys.argv[1])
import nist
from intervals import Counter, lm, mi, sh
from sherpa.optmethods import LevMar, NelderMead

logging.getLogger("sherpa").setLevel("CRITICAL")
warnings.simplefilter("ignore")
np.seterr(all="ignore")
inf = np.inf


def with_lmfit(method):
    def run(f, start, box, sd):
        mini = lm(f, start, box, nan_policy="propagate")
        r = mini.minimize(method)
        err = [p.stderr for p in r.params.values()] if r.errorbars else None
        return r.success, r.chisqr, err

    return run


def with_sherpa(method):
    def run(f, start, box, sd):
        fit, _ = sh(f, start, [(-1e30, 1e30)] * len(start), method)
        r = fit.fit()
        err = None if r.covar is None else np.sqrt(np.diag(r.covar))
        return r.succeeded, r.statval, err

    return run


def with_iminuit(f, start, box, sd):
    m = mi(f, start, box).migrad()
    m.hesse()
    return m.valid, m.fval, list(m.errors)


methods = {
    "iminuit migrad + hesse": with_iminuit,
    "lmfit leastsq (default)": with_lmfit("leastsq"),
    "lmfit least_squares": with_lmfit("least_squares"),
    "lmfit nelder": with_lmfit("nelder"),
    "Sherpa levmar (default)": with_sherpa(LevMar),
    "Sherpa neldermead": with_sherpa(NelderMead),
}

entries = json.loads(nist.FIXTURE.read_text())
for label, run in methods.items():
    right = wrong = admitted = raised = errors = 0
    calls = []
    bad = []
    for name, e in entries.items():
        raw = nist.residual(name, e)
        dof = len(e["rows"]) - len(e["solution"])
        scale = np.sqrt(dof / e["rss"])
        for k, start in enumerate(e["starts"]):
            f = Counter(lambda p: scale * raw(p))
            try:
                ok, chi2, err = run(f, start, [(-inf, inf)] * len(start), e["sd"])
            except Exception as ex:
                raised += 1
                bad.append(f"{name}/{k + 1}: {type(ex).__name__}")
                continue
            good = chi2 < dof + 0.01
            right += bool(ok and good)
            wrong += bool(ok and not good)
            admitted += not ok
            if ok and not good:
                bad.append(f"{name}/{k + 1}: {chi2 - dof:.2g}")
            if ok and good:
                calls.append(f.n)
                if err is not None:
                    errors += bool(np.allclose(err, e["sd"], rtol=0.01))
    print(
        f"{label:26s} right {right:2d}, success but wrong {wrong:2d}, failure reported {admitted:2d}, raised {raised}, "
        f"errors within 1 % {errors}, median calls {np.median(calls):.0f}  {bad}"
    )
