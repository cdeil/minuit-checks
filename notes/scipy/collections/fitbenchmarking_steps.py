"""Effect of the initial step sizes that FitBenchmarking gives to MIGRAD.

Its controller sets errors = 0.1 * start values, and replaces everything below 1e-12 by 1e-12,
so also the steps of all start values that are zero or negative.
"""

import numpy as np
from iminuit import Minuit
from testsets import problems

KINDS = {
    "default of iminuit": None,
    "FitBenchmarking": lambda x: np.maximum(0.1 * x, 1e-12),
    "repaired": lambda x: np.where(x == 0, 0.1, 0.1 * np.abs(x)),
}
np.seterr(all="ignore")
for name in ("neutron-muon", "more-wild"):
    table = {kind: [] for kind in KINDS}
    for p in problems([name]):
        if (p.x0 > 0).all():
            continue
        for kind, steps in KINDS.items():
            m = Minuit(p.f, p.x0)
            m.errordef = 1
            if steps:
                m.errors = steps(p.x0)
            m.migrad()
            solved = m.valid and m.fval - p.fbest < 0.01 * max(1, p.fbest / max(1, p.points - p.dim))
            table[kind].append((m.valid, solved, m.nfcn))
    for kind, rows in table.items():
        valid, solved, calls = zip(*rows)
        print(f"{name:14s} {kind:20s} {len(rows)} fits, valid {sum(valid)}, at the lowest minimum {sum(solved)}, median calls {np.median(calls):.0f}")
