# gh-27196: shgo calls the user's constraint at an uninitialized point
import numpy as np, scipy
from scipy.optimize import shgo, NonlinearConstraint
print("scipy", scipy.__version__)
outside = set()
for _ in range(200):
    junk = np.full(2, 1e200); del junk            # freed memory that np.empty may hand out again
    first = []
    def g(x):
        first.append(tuple(map(float, x))); return float(x[0] + x[1])
    shgo(lambda x: float(x[0] ** 2 + x[1] ** 2), [(1, 2)] * 2, constraints=NonlinearConstraint(g, 3, np.inf))
    if not all(1 <= v <= 2 for v in first[0]):
        outside.add(first[0])
print("bounds [1, 2]^2; points outside them in the very first constraint call:", sorted(outside)[:4], "different ones:", len(outside))
