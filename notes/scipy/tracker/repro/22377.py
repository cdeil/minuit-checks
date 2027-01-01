"""gh-22377: curve_fit with one point and a 1x1 covariance matrix."""
import numpy as np, scipy
from scipy.optimize import curve_fit
print(scipy.__version__)
f = lambda x, p: p*x**2
for sigma in (np.array([2.0]), np.array([[4.0]])):
    try:
        print(sigma.shape, curve_fit(f, np.array([3.]), np.array([144.]), p0=[3.], sigma=sigma, absolute_sigma=True))
    except Exception as e:
        print(sigma.shape, type(e).__name__, e)
