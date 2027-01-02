"""Write the convex box problems and their exact minima to a binary file for box.cxx.

usage: problems.py OUT COND [N] [START] [mixed]

With "mixed", each parameter has at random only a lower limit, only an upper limit, both or none.
"""
import sys

import boxio
import numpy as np
from lbfgsb_stall import minimum, problem

out, cond = sys.argv[1], float(sys.argv[2])
num = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
if len(sys.argv) > 5 and sys.argv[5] != "mixed":
    sys.exit(__doc__)
skipped = 0
records = []
for seed in range(start, start + num):
    f, g, A, c, lo, up, x0 = problem(seed, cond, quartic=False)
    A = 0.5 * (A + A.T)
    if len(sys.argv) > 5:
        kind = np.random.default_rng([seed, 1]).integers(0, 4, len(c))
        lo = np.where(kind % 2 == 1, -np.inf, lo)
        up = np.where(kind >= 2, np.inf, up)
    xm = minimum(A, c, lo, up)
    xm = np.where(xm - lo < 1e-12, lo, np.where(up - xm < 1e-12, up, xm))
    # optimality of the reference: the multiplier of each parameter has the right sign
    grad = A @ (xm - c)
    scale = np.abs(A) @ np.abs(xm - c) + 1
    kkt = np.where(xm <= lo, -np.minimum(grad, 0), np.where(xm >= up, np.maximum(grad, 0), np.abs(grad)))
    if np.any(kkt > 1e-9 * scale):
        skipped += 1
        continue
    d = xm - c
    records.append(boxio.pack(len(c), 0.5 * d @ A @ d, seed, A, c, lo, up, x0, xm))
boxio.write(out, records)
print(out, "records:", len(records), "problems without a reliable reference minimum:", skipped)
