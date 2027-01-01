# gh-26195: accuracy of the deprecated interior-point method in test_bug_6139
import warnings, numpy as np, scipy
from scipy.optimize import linprog
print("scipy", scipy.__version__)
warnings.simplefilter("ignore")
a = (np.array([1, 1, 1]), -np.array([[0., 1e6, 1.01e6]]), -np.array([1e7]), np.array([[1., 0., 0.], [-1000., 0., -1000.]]), np.array([5., -1e4]), (None, None))
for m, o in (("interior-point", {"sparse": True, "cholesky": False, "sym_pos": False}), ("interior-point", {}), ("highs", {})):
    try:
        r = linprog(*a, method=m, options=o)
        print(m, o, "success", r.success, "largest error in x", np.abs(r.x - [5, 4.95, 5]).max(), "(the test allows about 6e-8)")
    except Exception as e:
        print(m, type(e).__name__, e)
