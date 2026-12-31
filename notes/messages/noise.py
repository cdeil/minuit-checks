"""How often do good fits send a record at level WARNING?"""
import collections, logging, sys
import numpy as np
from iminuit import Minuit, cost
class H(logging.Handler):
    def emit(self, r): texts[r.levelname + " " + " ".join(r.getMessage().split()[:6])] += 1
texts = collections.Counter(); logging.getLogger("iminuit").addHandler(H()); logging.getLogger("iminuit").setLevel("WARNING")
rng = np.random.default_rng(1)
def pdf(x, mu, s): return np.exp(-0.5*((x-mu)/s)**2)/s/np.sqrt(2*np.pi)
def make(kind):
    if kind == "least squares":
        x = np.linspace(0, 1, 30); y = 1 + 2*x + rng.normal(0, .1, 30)
        m = Minuit(cost.LeastSquares(x, y, .1, lambda x, a, b: a + b*x), a=0, b=0)
    elif kind == "least squares, gradient":
        x = np.linspace(0, 1, 30); y = 1 + 2*x + rng.normal(0, .1, 30)
        c = cost.LeastSquares(x, y, .1, lambda x, a, b: a + b*x, grad=lambda x, a, b: np.array([np.ones_like(x), x]))
        m = Minuit(c, a=0, b=0, grad=c.grad)
    elif kind == "unbinned":
        m = Minuit(cost.UnbinnedNLL(rng.normal(.5, 1, 1000), pdf), mu=0, s=2); m.limits["s"] = (.01, 10)
    elif kind == "chi2 rosenbrock-like":
        a = rng.normal(1, .1); m = Minuit(lambda x, y: (a-x)**2 + 10*(y-x*x)**2, x=-1, y=1)
    return m
for kind in ("least squares", "least squares, gradient", "unbinned", "chi2 rosenbrock-like"):
    out = []
    for step in ("migrad", "hesse", "minos"):
        good = warned = 0; texts_all = collections.Counter()
        for _ in range(300):
            m = make(kind)
            if step != "migrad": logging.disable(100); m.migrad(); logging.disable(0)
            texts.clear(); getattr(m, step)()
            ok = m.valid and all(e.is_valid for e in m.merrors.values())
            good += ok; warned += ok and bool(texts); texts_all += texts
        out.append(f"{step}: {warned}/{good} {dict(texts_all.most_common(2))}")
    print(kind, *out, sep="\n   ")
