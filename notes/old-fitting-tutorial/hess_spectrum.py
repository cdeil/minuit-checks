"""Power-law fit to the flux points of HESS J1745-290: the fit of an unfinished fitting tutorial from 2012, with today's packages.

The parameters differ by 12 orders of magnitude. Data: Aharonian et al. (H.E.S.S. Collaboration), A&A 503, 817 (2009),
upper limits removed. Columns: energy in TeV, flux, lower and upper end of the error bar.
"""
import sys
import warnings

import iminuit
import lmfit
import numpy as np
import scipy
from iminuit import Minuit
from iminuit.cost import LeastSquares
from scipy.optimize import curve_fit

warnings.simplefilter("ignore")
data = np.loadtxt(sys.argv[1])
# as in 2012: "0.5 * (down + up)" was used as the error, which is the centre of the error bar, about the flux itself
x, y, down, up = data.T
errors = {"half width of the error bar": 0.5 * (up - down), "as in 2012 (centre of the bar)": 0.5 * (down + up)}


def power_law(x, norm, gamma):
    return norm * x**-gamma


def exact(p, yerr):
    """Covariance from the Gauss-Newton matrix and from the full second derivatives, both analytic."""
    norm, gamma = p
    f = power_law(x, norm, gamma)
    r = (f - y) / yerr
    lx = np.log(x)
    J = np.column_stack([f / norm, -f * lx]) / yerr[:, None]
    gn = J.T @ J
    d2 = np.array([[np.zeros_like(x), -f * lx / norm], [-f * lx / norm, f * lx**2]]) / yerr
    full = gn + np.einsum("i,jki->jk", r, d2)
    return np.linalg.inv(gn), np.linalg.inv(full)


def show(name, p, cov, extra=""):
    e = np.sqrt(np.diag(cov))
    print(f"  {name:34} norm {p[0]:.5e} +- {e[0]:.4e}   gamma {p[1]:.5f} +- {e[1]:.5f}   corr {cov[0, 1] / e[0] / e[1]:.4f} {extra}")


print("scipy", scipy.__version__, "lmfit", lmfit.__version__, "iminuit", iminuit.__version__)
for label, yerr in errors.items():
    print(f"\nerrors: {label}")
    p0 = (1e-12, 2.0)
    m = Minuit(LeastSquares(x, y, yerr, power_law), *p0)
    m.migrad()
    m.hesse()
    best = np.array(m.values)
    show("iminuit MIGRAD + HESSE", best, np.array(m.covariance), f"chi2 {m.fval:.4f} calls {m.nfcn} valid {m.valid}")
    m.minos()
    print(f"  {'iminuit MINOS':34} norm -{-m.merrors['norm'].lower:.4e} +{m.merrors['norm'].upper:.4e}   gamma -{-m.merrors['gamma'].lower:.5f} +{m.merrors['gamma'].upper:.5f}")
    for kw, name in (({}, "curve_fit, defaults"), ({"xtol": 1e-15}, "curve_fit, xtol=1e-15 (2012)"), ({"x_scale": "jac", "method": "trf"}, "curve_fit, trf, x_scale='jac'")):
        try:
            p, c = curve_fit(power_law, x, y, p0=p0, sigma=yerr, absolute_sigma=True, **kw)
            chi2 = np.sum(((y - power_law(x, *p)) / yerr) ** 2)
            show(name, p, c, f"chi2 {chi2:.4f}")
        except Exception as exc:
            print(f"  {name}: {type(exc).__name__} {exc}")
    r = lmfit.Model(power_law).fit(y, x=x, norm=p0[0], gamma=p0[1], weights=1 / yerr, scale_covar=False)
    show("lmfit leastsq, scale_covar=False", [r.params["norm"].value, r.params["gamma"].value], r.covar if r.covar is not None else np.full((2, 2), np.nan), f"chi2 {r.chisqr:.4f}")
    gn, full = exact(best, yerr)
    show("exact, Gauss-Newton matrix", best, gn)
    show("exact, full second derivatives", best, full)
