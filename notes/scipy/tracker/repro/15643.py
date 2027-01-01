"""gh-15643: the best point of a failed line search is thrown away."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
for m in ('CG', 'BFGS', 'L-BFGS-B', 'SLSQP', 'TNC'):
    seen = []
    r = minimize(lambda x: (seen.append(abs(x[0])), abs(x[0]))[1], 1.1, method=m, jac=np.sign)
    print(m, 'best seen', min(seen), 'returned', r.fun, r.success)
