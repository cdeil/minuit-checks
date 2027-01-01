"""gh-15717: trust-constr returns one multiplier per two-sided constraint."""
import numpy as np, scipy
from scipy.optimize import minimize, NonlinearConstraint, rosen
print(scipy.__version__)
g = lambda x: np.array([x[0]**2 + x[1], x[0]**2 - x[1]])
c1 = [{'type': 'ineq', 'fun': lambda x: g(x) + 100}, {'type': 'ineq', 'fun': lambda x: 1 - g(x)}]
for c in (c1, NonlinearConstraint(g, -100, 1)):
    r = minimize(rosen, np.ones(2), method='trust-constr', constraints=c); print([v.round(5) for v in r.v])
