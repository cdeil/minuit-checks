"""gh-13597: lsq_linear with a sparse matrix: peak memory against the size of the matrix (scaled down by 10)."""
import resource, sys, numpy as np, scipy, scipy.sparse as sp, tracemalloc
from scipy.optimize import lsq_linear
print(scipy.__version__)
rng = np.random.default_rng(1)
A = sp.random(5253, 1032, density=0.26, format='csr', dtype=np.float32, **({'rng': 1} if scipy.__version__[0] == '2' else {'random_state': 1}))
b = A @ np.clip(rng.normal(size=1032), 0, None) + rng.normal(size=5253)
size = A.data.nbytes + A.indices.nbytes + A.indptr.nbytes
tracemalloc.start()
r = lsq_linear(A, b, tol=1e-6, lsmr_tol='auto', max_iter=50, bounds=(0, np.inf), lsq_solver='lsmr')
peak = tracemalloc.get_traced_memory()[1]
print(f'matrix {size/1e6:.0f} MB, peak {peak/1e6:.0f} MB = {peak/size:.1f} x, nit {r.nit}, {r.message}')
