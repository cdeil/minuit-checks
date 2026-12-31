import sys, subprocess, textwrap
methods = [None, "Nelder-Mead", "Powell", "CG", "BFGS", "Newton-CG", "L-BFGS-B", "TNC", "COBYLA", "COBYQA", "SLSQP", "trust-constr", "dogleg", "trust-ncg", "trust-exact", "trust-krylov"]
code = textwrap.dedent('''
import sys, warnings, numpy as np
warnings.simplefilter("ignore")
from iminuit import Minuit
method = None if sys.argv[1] == "None" else sys.argv[1]
def fcn(x, y): return (x - 1) ** 2 + (y - 2) ** 2
def grad(x, y): return np.array([2 * (x - 1), 2 * (y - 2)])
def hess(x, y): return np.array([[2.0, 0.0], [0.0, 2.0]])
m = Minuit(fcn, 3, 4, grad=grad)
m.fixed = True
kw = {"hess": hess} if method in ("Newton-CG", "dogleg", "trust-ncg", "trust-exact", "trust-krylov") else {}
try:
    m.scipy(method=method, **kw)
    print("ok valid=%s fval=%s nfcn=%s values=%s" % (m.valid, m.fval, m.nfcn, tuple(m.values)))
except BaseException as e:
    print("raised %s: %s" % (type(e).__name__, str(e)[:90]))
''')
for meth in methods:
    r = subprocess.run([sys.executable, "-c", code, str(meth)], capture_output=True, text=True)
    out = (r.stdout.strip() or r.stderr.strip().splitlines()[-1][:110] if (r.stdout.strip() or r.stderr.strip()) else "")
    print(f"{str(meth):13s} rc={r.returncode:4d} {out}")
