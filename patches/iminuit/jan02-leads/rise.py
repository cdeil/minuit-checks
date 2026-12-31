"""The check with two calls along the weakest direction, on the 122 fits with a reference and on common correlations."""

import sys, warnings
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[3] / "fit-cases" / "dimensions")
)
import numpy as np
from cases import suite
from reference import load
from common import fit
from iminuit import Minuit

np.seterr(all="ignore")
warnings.simplefilter("ignore")


def rise(f, m, up, lim, k):
    x = np.array(m.values)
    C = np.asarray(m.covariance)
    s = np.sqrt(np.diag(C))
    w, v = np.linalg.eigh(C / np.outer(s, s))
    d = s * v[:, k] * np.sqrt(max(w[k], 0))
    for y in (x + d, x - d):
        if any(
            (l is not None and a < l) or (h is not None and a > h)
            for a, (l, h) in zip(y, lim)
        ):
            return None
    return (f(x + d) + f(x - d) - 2 * m.fval) / 2 / up


out = []
ref = load()
for c in suite():
    count = [0]

    def g(x):
        count[0] += 1
        if count[0] > 100000:
            raise RuntimeError
        return float(c.f(np.asarray(x)))

    for st in (0, 1):
        count[0] = 0
        m = Minuit(g, np.array(c.start))
        m.errordef = c.up
        m.limits = c.limits
        m.strategy = st
        try:
            m.migrad()
        except RuntimeError:
            continue
        if not m.valid or m.covariance is None:
            continue
        r = ref[c.name]
        good = None
        if c.kind != "none":
            ex = (float(c.exact(np.array(m.values))) - r["fval"]) / c.up
            good = ex <= 0.01
            if c.kind == "regular":
                e = np.sqrt(np.diag(np.asarray(m.covariance)))[r["free"]] / r["sigma"]
                er = (float(e.min()), float(e.max()))
            else:
                er = None
        else:
            ex = None
            er = None
        out.append(
            (
                st,
                c.name,
                m.accurate,
                good,
                er,
                rise(c.f, m, c.up, c.limits, -1),
                rise(c.f, m, c.up, c.limits, 0),
            )
        )


def bad(o):
    return (
        o[3] is None
        or o[3] == False
        or (o[4] and (o[4][0] < 0.5 or o[4][1] > 2))
        or o[4] is None
    )


for st in (1, 0):
    R = [o for o in out if o[0] == st]
    for lo, hi in ((0.5, 2), (0.25, 4), (0.1, 10)):
        fl = lambda o: o[5] is not None and not lo < o[5] < hi
        print(
            st,
            lo,
            "bad",
            sum(map(bool, map(bad, R))),
            "caught",
            [(o[1], o[2], o[5]) for o in R if bad(o) and fl(o)],
            "false alarms",
            [(o[1], o[5]) for o in R if not bad(o) and fl(o)],
            "skipped",
            sum(o[5] is None for o in R),
            "good",
            sum(not bad(o) for o in R),
        )
print(
    "bad not caught",
    [
        (o[1], o[2:])
        for o in out
        if o[0] == 1 and bad(o) and (o[5] is None or 0.5 < o[5] < 2)
    ],
)
for n, gap in ((10, 1e-6), (20, 1e-5), (20, 1e-6), (50, 1e-5), (50, 1e-6)):
    r = np.random.default_rng([n, round(-np.log10(gap))])
    cs = r.uniform(1, 2, (50, n))
    t = [0] * 6
    from cases import equicorrelated

    for c in cs:
        m = fit(n, 1 - gap, c, False, 1)
        if not m.valid:
            continue
        p = equicorrelated(n, 1 - gap, np.ones(n))
        q = rise(lambda x: (x - c) @ p @ (x - c), m, 1, [(None, None)] * n, -1)
        wrong = m.fval > 0.01 or max(m.errors) < 0.9
        t[0] += 1
        t[1] += wrong
        t[2] += wrong and m.accurate
        t[3] += wrong and not 0.5 < q < 2
        t[4] += (not wrong) and not 0.5 < q < 2
        t[5] += wrong and m.accurate and not 0.5 < q < 2
    print(
        n,
        gap,
        "valid",
        t[0],
        "wrong",
        t[1],
        "wrong&acc",
        t[2],
        "caught",
        t[3],
        "false",
        t[4],
        "caught of acc",
        t[5],
    )
