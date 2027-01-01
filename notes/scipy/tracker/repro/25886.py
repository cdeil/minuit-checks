# gh-25886: isotonic_regression writes outside its array for empty input
# The crash depends on the memory allocator. The write itself is visible when the
# kernel gets a length-1 view of a longer array, as isotonic_regression allocates it (n + 1).
import numpy as np, scipy
from scipy.optimize import isotonic_regression
from scipy.optimize._pava_pybind import pava
print("scipy", scipy.__version__)
memory = np.full(4, -1, dtype=np.intp)
pava(np.empty(0), np.empty(0), memory[:1])
print("array of length 1 passed; memory behind it, must stay -1:", memory[1:])
for _ in range(20000):
    r = isotonic_regression(np.array([]))
print("20000 calls survived here; result: x", r.x, "weights", r.weights, "blocks", r.blocks)
