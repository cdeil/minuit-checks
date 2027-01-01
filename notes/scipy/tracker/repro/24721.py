"""Exact Newton with a user Jacobian: what root() does, and what the private nonlin_solve can do (dense and sparse)."""
import numpy as np, scipy
import scipy.sparse as sp
from scipy.optimize import root, _nonlin
print("scipy", scipy.__version__)
n = 1000
L = sp.diags_array([-np.ones(n-1), 2*np.ones(n), -np.ones(n-1)], offsets=[-1, 0, 1]).tocsr()
def f(x):
    return L @ x + 0.1*x**3 - 1
def J(x):
    return (L + sp.diags_array(0.3*x**2)).tocsr()
def report(name, call):
    try:
        x = call()
        print(name, "max|f|", np.abs(f(x)).max())
    except Exception as e:
        print(name, type(e).__name__, str(e)[:110])
report("root hybr, sparse jac:", lambda: root(f, np.ones(n), jac=J, method="hybr").x)
report("root krylov, jac given:", lambda: root(f, np.ones(n), jac=J, method="krylov").x)
report("nonlin_solve(jacobian=callable, sparse):", lambda: _nonlin.nonlin_solve(f, np.ones(n), jacobian=J, f_tol=1e-10))
report("nonlin_solve(jacobian=callable, dense):", lambda: _nonlin.nonlin_solve(f, np.ones(n), jacobian=lambda x: J(x).toarray(), f_tol=1e-10))
