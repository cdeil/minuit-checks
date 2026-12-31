import sys, timeit, warnings
import numpy as np
warnings.simplefilter("ignore")
from iminuit import Minuit, cost
from iminuit.pdg_format import pdg_format
what = sys.argv[1]
rng = np.random.default_rng(1)
def t(f, number=None):
    tm = timeit.Timer(f)
    if number is None:
        number, _ = tm.autorange()
    return min(tm.repeat(7, number)) / number * 1e6  # microseconds
def gauss_cdf(x, mu, sigma):
    from math import erf
    return 0.5 * (1 + np.vectorize(erf)((x - mu) / (sigma * 2**0.5)))
out = []
if what == "poisson":
    for nb in (20, 1000):
        xe = np.linspace(-3, 3, nb + 1)
        n = rng.poisson(1000 / nb * np.ones(nb)).astype(float)
        def cdf(x, mu, sigma):
            return 1 / (1 + np.exp(-(x - mu) / sigma))
        c = cost.ExtendedBinnedNLL(n, xe, lambda x, s, mu, sigma: s * cdf(x, mu, sigma))
        c(900.0, 0.1, 1.0)
        out.append((f"ExtendedBinnedNLL value, {nb} bins", t(lambda: c(900.0, 0.1, 1.0))))
        c2 = cost.BinnedNLL(n, xe, cdf)
        c2(0.1, 1.0)
        out.append((f"BinnedNLL value, {nb} bins", t(lambda: c2(0.1, 1.0))))
elif what == "unbinned":
    x = rng.normal(size=1000)
    def pdf(x, mu, sigma):
        return np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * (2 * np.pi) ** 0.5)
    def pdf_grad(x, mu, sigma):
        p = pdf(x, mu, sigma); z = (x - mu) / sigma
        return np.array([p * z / sigma, p * (z**2 - 1) / sigma])
    c = cost.UnbinnedNLL(x, pdf, grad=pdf_grad)
    c.grad(0.1, 1.1)
    out.append(("UnbinnedNLL gradient, 1000 points", t(lambda: c.grad(0.1, 1.1))))
    out.append(("UnbinnedNLL value, 1000 points", t(lambda: c(0.1, 1.1))))
elif what == "constraint":
    c = cost.NormalConstraint("a", 1.0, 0.1)
    out.append(("NormalConstraint value, 1 parameter", t(lambda: c(1.05))))
    out.append(("NormalConstraint gradient, 1 parameter", t(lambda: c.grad(1.05))))
    c5 = cost.NormalConstraint(list("abcde"), np.ones(5), 0.1 * np.ones(5))
    out.append(("NormalConstraint value, 5 parameters", t(lambda: c5(1.05, 1, 1, 1, 1))))
    out.append(("NormalConstraint construction", t(lambda: cost.NormalConstraint("a", 1.0, 0.1))))
elif what == "template":
    for nb in (20, 1000):
        xe = np.linspace(0, 1, nb + 1)
        t1 = rng.poisson(5000 / nb * np.ones(nb)).astype(float)
        t2 = rng.poisson(5000 / nb * np.linspace(0.5, 1.5, nb)).astype(float)
        n = rng.poisson(0.1 * t1 + 0.1 * t2).astype(float)
        for method in ("da", "asy"):
            c = cost.Template(n, xe, (t1, t2), method=method)
            c(500.0, 500.0); c.grad(500.0, 500.0)
            out.append((f"Template {method} value, {nb} bins", t(lambda: c(500.0, 500.0))))
            out.append((f"Template {method} gradient, {nb} bins", t(lambda: c.grad(500.0, 500.0))))
elif what == "scipy":
    def fcn(a, b): return (a - 1) ** 2 + (b - 2) ** 2
    def run():
        m = Minuit(fcn, 3, 4); m.scipy(method="Nelder-Mead"); return m
    m = run(); calls = m.nfcn
    out.append((f"Minuit.scipy Nelder-Mead, whole fit ({calls} calls)", t(run, 20)))
    def run2():
        m = Minuit(fcn, 3, 4); m.scipy(); return m
    out.append((f"Minuit.scipy BFGS, whole fit ({run2().nfcn} calls)", t(run2, 20)))
elif what == "pdg":
    out.append(("pdg_format(1.2345, 0.012)", t(lambda: pdg_format(1.2345, 0.012))))
    out.append(("pdg_format(1.2345, 0.012, 0.034)", t(lambda: pdg_format(1.2345, 0.012, 0.034))))
elif what == "dtype":
    n = rng.poisson(10, size=1000).astype(">f8"); xe = np.linspace(0, 1, 1001)
    def cdf(x, a): return x**a
    out.append(("BinnedNLL construction, 1000 bins", t(lambda: cost.BinnedNLL(n, xe, cdf))))
    c = cost.BinnedNLL(n.astype(float), xe, cdf)
    out.append(("BinnedNLL value, 1000 bins", t(lambda: c(1.0))))
elif what == "describe":
    from typing import Annotated
    from iminuit.util import describe
    from iminuit.typing import Gt
    def f(a: Annotated[float, Gt(0)], b: float, c): ...
    def g(a: "Annotated[float, Gt(0)]", b: "float", c): ...
    out.append(("describe, annotations as objects", t(lambda: describe(f, annotations=True))))
    out.append(("describe, annotations as strings", t(lambda: describe(g, annotations=True))))
    out.append(("Minuit construction", t(lambda: Minuit(f, 1, 2, 3))))
for k, v in out:
    print(f"{k}\t{v:.3f}")
