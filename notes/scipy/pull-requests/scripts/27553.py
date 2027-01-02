"""root with jac=True for methods that do not use the Jacobian."""
import numpy as np, warnings
from scipy.optimize import root
warnings.simplefilter("ignore")
F = lambda x, a=1.: np.cos(x)*.3+.2*x[::-1]-a*x+.1; J = lambda x, a=1.: np.eye(len(x))
for m in ("hybr", "lm", "broyden1", "broyden2", "anderson", "linearmixing", "diagbroyden", "excitingmixing", "krylov", "df-sane"):
    for n in (1, 3):
        for args in ((), (1.2,)):
            out = []
            for jac in (None, True):
                n_ = [0]
                def f(x, *a): n_[0] += 1; return (F(x, *a), J(x, *a)) if jac else F(x, *a)
                try: R = root(f, np.zeros(n), args=args, method=m, jac=jac if m not in ("hybr", "lm") else None if not jac else None) if m in ("hybr", "lm") and not jac else root(f, np.zeros(n), args=args, method=m, jac=jac); out.append((R.success, np.round(R.x, 6).tolist(), R.nfev, n_[0]))
                except Exception as e: out.append(type(e).__name__+": "+str(e)[:60])
            print(m, n, args, out[0], "| jac=True:", "same" if out[0] == out[1] else out[1])
