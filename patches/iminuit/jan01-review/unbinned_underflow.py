"""Unbinned fits with an analytic gradient whose PDF underflows for some points."""

import warnings

import numpy as np

from iminuit import Minuit
from iminuit.cost import ExtendedUnbinnedNLL, UnbinnedNLL

warnings.simplefilter("ignore")
rng = np.random.default_rng(5)


def pdf(x, mu, sigma):
    z = (x - mu) / sigma
    return np.exp(-0.5 * z * z) / (np.sqrt(2 * np.pi) * sigma)


def grad(x, mu, sigma):
    z = (x - mu) / sigma
    f = pdf(x, mu, sigma)
    return np.array([f * z / sigma, f * (z * z - 1) / sigma])


x = rng.normal(0, 1, 1000)
print("case | grad | valid | mu | sigma | error mu | nfcn | ngrad | grad(start)")
for label, data, start in (
    ("start close", x, (0.5, 1.5)),
    ("start with sigma too small", x, (0.0, 0.05)),
    ("one outlier at 50", np.append(x, 50.0), (0.0, 1.0)),
    ("start far away", x, (60.0, 1.0)),
):
    for use in (False, True):
        c = UnbinnedNLL(data, pdf, grad=grad)
        m = Minuit(c, *start, grad=use)
        m.limits["sigma"] = (0.01, None)
        m.migrad(ncall=2000)
        print(label, use, m.valid, *(f"{v:.5g}" for v in (*m.values, m.errors[0])),
              m.nfcn, m.ngrad, c.grad(*start), sep=" | ")
for use in (False, True):
    c = ExtendedUnbinnedNLL(
        np.append(x, 50.0),
        lambda x, n, mu, s: (n, n * pdf(x, mu, s)),
        grad=lambda x, n, mu, s: (
            np.array([1.0, 0, 0]),
            np.concatenate([pdf(x, mu, s)[None], n * grad(x, mu, s)]),
        ),
    )
    m = Minuit(c, 1000, 0, 1, grad=use)
    m.limits["mu"] = (None, None)
    m.limits[0] = (1, None)
    m.limits[2] = (0.01, None)
    m.migrad(ncall=3000)
    print("extended, outlier", use, m.valid, *(f"{v:.5g}" for v in (*m.values, m.errors[1])), m.nfcn, m.ngrad, sep=" | ")
