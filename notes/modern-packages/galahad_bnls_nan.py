"""bnls calls the residual function without end if it returns NaN.

DEVGLA1 of CUTEst (De Villiers and Glasser: 24 points, 4 parameters), with the residuals multiplied by 14.
The first step goes to x[1] = -45.5, where x[1] ** t is NaN. From then on bnls.solve asks for the residuals
at this point again and again. The script stops itself after 100,000 calls.
"""
import os

import numpy as np
from galahad import bnls

n, m = 4, 24
t = 0.1 * np.arange(m)
y = 60.137 * 1.371**t * np.sin(3.112 * t + 1.761)
calls = 0


def eval_r(x):
    global calls
    calls += 1
    with np.errstate(invalid="ignore"):
        r = 14 * (x[0] * x[1] ** t * np.sin(x[2] * t + x[3]) - y)
    if calls <= 4 or calls == 100_000:
        print(f"call {calls}: x = {x}, finite: {bool(np.all(np.isfinite(r)))}", flush=True)
    if calls == 100_000:
        os._exit(1)
    return r


def eval_jr(x):  # dense, by rows
    with np.errstate(invalid="ignore"):
        s, c, p = np.sin(x[2] * t + x[3]), np.cos(x[2] * t + x[3]), x[1] ** t
        j = np.column_stack([p * s, x[0] * t * x[1] ** (t - 1) * s, x[0] * p * t * c, x[0] * p * c])
    return 14 * j.ravel()


options = bnls.initialize()
options["print_level"] = 0
options["maxit"] = 20
options["jacobian_available"] = 2
options["blls_options"]["sbls_options"]["symmetric_linear_solver"] = "sytr"
options["blls_options"]["sbls_options"]["definite_linear_solver"] = "potr"
bnls.load(n, m, "dense", n * m, None, None, 0, None, options)
x_l, x_u = np.full(n, -np.inf), np.full(n, np.inf)
x, z, r, g, x_stat = bnls.solve(n, m, x_l, x_u, np.full(n, 2.0), eval_r, n * m, eval_jr, np.ones(m))
inform = bnls.information()
print("status", inform["status"], "iterations", inform["iter"], "calls", calls, "x", x)
bnls.terminate()
