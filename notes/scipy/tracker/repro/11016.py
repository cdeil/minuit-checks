# gh-11016: optimize.brute builds a dense grid; memory = (ndim + 1 or more) * number of points * 8 bytes
import tracemalloc, numpy as np, scipy
from scipy.optimize import brute
print("scipy", scipy.__version__)
n = 60
tracemalloc.start()
x = brute(lambda x: float(np.sum(x)), [(0, 1)] * 3, Ns=n, finish=None)
print(f"points {n**3}, peak memory {tracemalloc.get_traced_memory()[1] / (8 * n**3):.1f} float64 per point")
