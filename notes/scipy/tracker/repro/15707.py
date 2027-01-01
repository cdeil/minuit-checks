# gh-15707, gh-19451: the deprecated linprog methods, and callbacks with HiGHS
import warnings, scipy
from scipy.optimize import linprog, milp
print("scipy", scipy.__version__)
for m in ("simplex", "revised simplex", "interior-point", "highs"):
    for cb in (None, lambda r: None):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            try:
                r = linprog([-1, -2], A_ub=[[1, 1]], b_ub=[1], method=m, callback=cb)
                out = f"fun {r.fun:.3f}"
            except Exception as e:
                out = f"{type(e).__name__}: {e}"
        print(f"{m:16s} callback {cb is not None}: {out[:110]} {[x.category.__name__ + ' ' + ' '.join(str(x.message).split())[-95:] for x in w]}")
