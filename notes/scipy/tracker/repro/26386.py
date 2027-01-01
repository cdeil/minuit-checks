"""gh-26386: line_search raises ValueError for large but valid c1."""
import numpy as np, scipy
from scipy.optimize import line_search
print(scipy.__version__)
x = np.array([1.5]); g = lambda x: 4*x**3
for c1 in (1e-4, 0.3, 0.4):
    try: print(c1, line_search(lambda x: x[0]**4, g, x, -g(x), c1=c1)[:3])
    except Exception as e: print(c1, type(e).__name__, e)
