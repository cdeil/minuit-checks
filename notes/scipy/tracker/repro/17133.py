# gh-17133: basinhopping(disp=True) prints the function values with 6 digits only
import numpy as np, scipy
from scipy.optimize import basinhopping
print("scipy", scipy.__version__)
np.set_printoptions(precision=12)
kw = {"rng": 1}
try:
    basinhopping(lambda x: 2.38367e6 + np.cos(3 * x[0]) + 0.01 * x[0] ** 2, [1.0], niter=4, disp=True, **kw)
except TypeError:
    basinhopping(lambda x: 2.38367e6 + np.cos(3 * x[0]) + 0.01 * x[0] ** 2, [1.0], niter=4, disp=True, seed=1)
