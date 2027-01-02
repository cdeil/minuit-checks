"""Fits that look like real ones, with parameters at limits.

usage: real.py OUT N [SEED]      (the iminuit on PYTHONPATH is used)

Families
  yields     extended binned fit of 2 to 6 known templates, all yields >= 0. Convex, so the minimum is unique.
  signal     extended binned fit of a Gaussian peak on an exponential: signal >= 0, width >= half a bin, free or fixed mean.
  fraction   binned fit of the fraction in [0, 1] and the parameters of two components.
  curve      least squares fit of two exponentials and a constant, amplitudes >= 0, decay constants in a range.
Each data set is fitted from three starts: near the truth, the small yields at their limit, and a crude guess.
One line per fit: family, number, start, strategy, valid, accurate, calls, fval, fall, parameters.
"fall" is how far the function falls if one parameter alone is moved inwards from its value, following a monotone
decrease only, so a different local minimum behind a barrier does not count.
"""
import sys
import numpy as np
from iminuit import Minuit, cost
from iminuit.warnings import IMinuitWarning
from scipy.stats import norm
import warnings

warnings.simplefilter("ignore")
out, num = sys.argv[1], int(sys.argv[2])
first = int(sys.argv[3]) if len(sys.argv) > 3 else 0
if not 0 < num <= 100000 or first < 0:
    sys.exit(__doc__)


def expcdf(x, slope, a, b):
    return (np.exp(-slope * (x - a)) - 1) / (np.exp(-slope * (b - a)) - 1) if abs(slope) > 1e-9 else (x - a) / (b - a)


def yields(r):
    k = int(r.integers(2, 7)); xe = np.linspace(0, 1, int(r.integers(15, 60)))
    mu = np.sort(r.uniform(0, 1, k)); sig = r.uniform(.05, .4, k)
    def shape(i, x):
        z = norm.cdf(1, mu[i], sig[i]) - norm.cdf(0, mu[i], sig[i])
        return (norm.cdf(x, mu[i], sig[i]) - norm.cdf(0, mu[i], sig[i])) / z
    S = np.array([shape(i, xe) for i in range(k)])
    truth = np.where(r.random(k) < .4, 0, 10 ** r.uniform(0.5, 3.5, k))
    n = r.poisson(np.diff(truth @ S))
    c = cost.ExtendedBinnedNLL(n, xe, lambda x, *p: np.asarray(p) @ S, name=[f"n{i}" for i in range(k)])
    lim = [(0, None)] * k
    return c, lim, [truth + .1 * np.sqrt(truth + 1), np.where(np.arange(k) == k // 2, n.sum(), 0), np.full(k, n.sum() / k)], None


def signal(r):
    xe = np.linspace(0, 10, int(r.integers(20, 80))); w = xe[1]; free = r.random() < .5
    s, b, mu, sg, sl = r.choice([0, 3, 10, 30, 100.]), 10 ** r.uniform(1.5, 4), r.uniform(2, 8), r.uniform(.3, 1), r.uniform(.05, .6)
    def model(x, s, b, mu, sg, sl):
        return s * norm.cdf(x, mu, sg) + b * expcdf(x, sl, 0, 10)
    n = r.poisson(np.diff(model(xe, s, b, mu, sg, sl)))
    c = cost.ExtendedBinnedNLL(n, xe, model)
    lim = [(0, None), (0, None), (1, 9), (w / 2, 3), (0, 3)]
    return c, lim, [[s + 1, b, mu, sg, sl], [0, n.sum(), mu, sg, .1], [.1 * n.sum(), .9 * n.sum(), 5, 1, .1]], None if free else ["mu", "sg"]


def fraction(r):
    xe = np.linspace(0, 1, int(r.integers(20, 60))); f = r.choice([0, .02, .2, .8, 1]); mu, sg, sl = r.uniform(.2, .8), r.uniform(.03, .15), r.uniform(0, 4)
    def model(x, f, mu, sg, sl):
        z = norm.cdf([0, 1], mu, sg)
        return f * (norm.cdf(x, mu, sg) - z[0]) / (z[1] - z[0]) + (1 - f) * expcdf(x, sl, 0, 1)
    n = r.multinomial(int(10 ** r.uniform(2, 4)), np.diff(model(xe, f, mu, sg, sl)))
    c = cost.BinnedNLL(n, xe, model)
    return c, [(0, 1), (0, 1), (.01, 1), (-10, 10)], [[min(f + .05, .95), mu, sg, sl], [0, mu, sg, 1], [.5, .5, .1, 1]], None


def curve(r):
    x = np.linspace(0, 10, int(r.integers(15, 60))); a, b, c0 = 10 ** r.uniform(0, 2), r.choice([0, 1, 10.]), r.choice([0, 0.5, 5.])
    t1, t2 = r.uniform(.3, 2), r.uniform(3, 10)
    def model(x, a, t1, b, t2, c0):
        return a * np.exp(-x / t1) + b * np.exp(-x / t2) + c0
    err = np.sqrt(model(x, a, t1, b, t2, c0) + .1) * r.uniform(.05, .5)
    y = r.normal(model(x, a, t1, b, t2, c0), err)
    c = cost.LeastSquares(x, y, err, model)
    return c, [(0, None), (.1, 3), (0, None), (2, 30), (0, None)], [[a * 1.1, t1, b + .1, t2, c0 + .1], [max(y), 1, 0, 5, 0], [1, 1, 1, 5, 1]], None


def fall(c, m):
    """The largest monotone fall of the cost when one parameter alone moves, and the parameter."""
    p = np.array(m.values); f0 = c(*p); best = (0.0, -1)
    for i, (lo, up) in enumerate(m.limits):
        if m.fixed[i]:
            continue
        lo = -np.inf if lo is None else lo; up = np.inf if up is None else up
        span = min(up - lo, max(10 * abs(p[i]), 1e3 if c.ndata and up == np.inf else 1))
        for sign in (1, -1):
            last = f0
            for h in span * np.geomspace(1e-9, 1, 46):
                q = p.copy(); q[i] = p[i] + sign * h
                if not lo <= q[i] <= up:
                    break
                f = c(*q)
                if not f < last + 1e-9 * (1 + abs(f0)):
                    break
                last = min(last, f)
            if f0 - last > best[0]:
                best = (f0 - last, i)
    return best


with open(out + ".part", "w") as file:
    for k in range(first, first + num):
        for name, make in (("yields", yields), ("signal", signal), ("fraction", fraction), ("curve", curve)):
            c, lim, starts, fixed = make(np.random.default_rng([k, len(name)]))
            for j, start in enumerate(starts):
                for s in (0, 1, 2):
                    m = Minuit(c, *np.asarray(start, float)); m.limits = lim; m.strategy = s
                    if fixed:
                        m.fixed[fixed] = True
                    m.migrad()
                    d, i = fall(c, m)
                    print(name, k, j, s, int(m.valid), int(m.accurate), m.nfcn, "%.12g" % m.fval, "%.4g" % d, m.parameters[i] if i >= 0 else "-", *("%.8g" % v for v in m.values), file=file)
import os
os.replace(out + ".part", out)
