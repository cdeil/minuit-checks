import sys, warnings
import numpy as np, iminuit
from iminuit import cost
try:
    import numba; nb = numba.__version__
except ImportError: nb = "none"
def run(label, make, *args):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        try: v = make()(*args)
        except Exception as e: v = type(e).__name__
    print(f"  {label:34s} {v!s:24.24s} {sorted({str(i.message) for i in w}) or 'silent'}")
print(f"iminuit {iminuit.__version__} numpy {np.__version__} numba {nb}")
x = np.array([1.0, 2.0])
xe = np.array([0.0, 1.0, 2.0]); n = np.array([3.0, 4.0])
run("UnbinnedNLL negative pdf", lambda: cost.UnbinnedNLL(x, lambda x, a: a * x), -1.0)
run("UnbinnedNLL zero pdf", lambda: cost.UnbinnedNLL(x, lambda x, a: a * x), 0.0)
run("UnbinnedNLL log=True nan", lambda: cost.UnbinnedNLL(x, lambda x, a: np.full_like(x, np.nan), log=True), -1.0)
run("ExtendedUnbinnedNLL negative", lambda: cost.ExtendedUnbinnedNLL(x, lambda x, a: (a, a * x)), -1.0)
run("BinnedNLL negative cdf", lambda: cost.BinnedNLL(n, xe, lambda x, a: a * x), -1.0)
run("ExtendedBinnedNLL negative cdf", lambda: cost.ExtendedBinnedNLL(n, xe, lambda x, a: a * x), -1.0)
run("LeastSquares model nan", lambda: cost.LeastSquares(x, n, 1.0, lambda x, a: a * x * np.nan), -1.0)
run("Template negative yield", lambda: cost.Template(n, xe, (n, n[::-1])), -1.0, -1.0)
def fit():
    r = np.random.default_rng(1).normal(0, 0.1, 100)
    from iminuit import Minuit
    f = lambda x, m, s: np.exp(-0.5 * ((x - m) / s) ** 2) / (np.sqrt(2 * np.pi) * s)
    m = Minuit(cost.UnbinnedNLL(r, f), 0.0, 1.0); m.migrad()
    return lambda: f"valid={m.valid} s={m.values['s']:.3f}"
run("normal fit, sigma unlimited", fit)
