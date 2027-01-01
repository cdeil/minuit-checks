"""Every small combination of variables, constraints and bounds of SLSQP, to check the
workspace formula. Run with the sanitizers. Arguments: largest n, 1 to allow meq > n."""
import itertools
import sys
import numpy as np
from scipy.optimize import minimize

top, over = int(sys.argv[1]), int(sys.argv[2])
runs = 0
status = {}
for n in range(1, top + 1):
    for meq, mieq, bounds, kind in itertools.product(range(0, 3 * top if over else n + 1), (0, 1, 2, n, 3 * n), (0, 1, 2), range(3)):
        r = np.random.default_rng(runs)
        A, C = r.normal(size=(meq, n)), r.normal(size=(mieq, n))
        if kind == 1:  # dependent or inconsistent constraints: the augmented problem
            A[:] = 1
            C[:] = 1
        cons = []
        if meq:
            cons.append(dict(type="eq", fun=lambda x: A @ x - np.arange(meq) * (kind > 0), jac=lambda x: A))
        if mieq:
            cons.append(dict(type="ineq", fun=lambda x: C @ x - 1 - 5 * kind, jac=lambda x: C))
        b = [None, [(-1, 1)] * n, [(0, None)] * n][bounds]
        print(f"CASE grid n={n},meq={meq},mieq={mieq},bounds={bounds},kind={kind}", file=sys.stderr, flush=True)
        res = minimize(lambda x: ((x - 2) ** 2).sum(), np.zeros(n), jac=lambda x: 2 * (x - 2), bounds=b, constraints=cons,
                       method="SLSQP", options=dict(maxiter=20))
        status[res.status] = status.get(res.status, 0) + 1
        runs += 1
print(runs, "runs, status", dict(sorted(status.items())))
