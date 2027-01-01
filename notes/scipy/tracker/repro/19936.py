"""gh-19936: approx_fprime squeezes dimensions."""
import numpy as np, scipy
from scipy.optimize import approx_fprime
print(scipy.__version__)
for m, n in ((3, 2), (1, 2), (3, 1), (1, 1)):
    print('m', m, 'n', n, 'shape', approx_fprime(np.ones(n), lambda x: np.full(m, x.sum())).shape)
