"""gh-4777: leastsq with inf or nan in the residuals or the Jacobian: crash or quiet success."""
import numpy as np, scipy
from scipy.optimize import leastsq
print(scipy.__version__)
for bad in (np.inf, np.nan):
    x, cov, info, msg, ier = leastsq(lambda x: np.hstack((bad, x)), [3., 3.], full_output=True)
    print('residual', bad, 'x', x, 'ier', ier, 'cov', cov, msg[:70])
    x, cov, info, msg, ier = leastsq(lambda x: x - 1, [3., 3.], Dfun=lambda x: np.array([[1., bad], [0., 1.]]), full_output=True)
    print('Jacobian', bad, 'x', x, 'ier', ier, msg[:70])
