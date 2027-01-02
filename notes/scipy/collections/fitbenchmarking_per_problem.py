"""Per problem: MIGRAD with three kinds of first steps, on the neutron and muon problems with a start value <= 0."""
import numpy as np
from iminuit import Minuit
from testsets import problems
np.seterr(all="ignore")
KINDS = {"default": None, "fitbenchmarking": lambda x: np.maximum(0.1 * x, 1e-12), "abs": lambda x: np.where(x == 0, 0.1, 0.1 * np.abs(x))}
tot = {k: [0, 0, []] for k in KINDS}
for p in problems(["neutron-muon"]):
    if (p.x0 > 0).all(): continue
    row = []
    for kind, steps in KINDS.items():
        m = Minuit(p.f, p.x0); m.errordef = 1
        if steps: m.errors = steps(p.x0)
        m.migrad()
        solved = m.valid and m.fval - p.fbest < 0.01 * max(1, p.fbest / max(1, p.points - p.dim))
        tot[kind][0] += m.valid; tot[kind][1] += solved; tot[kind][2].append(m.nfcn)
        row.append(f"{m.fval:.5g} {'ok' if solved else '--'} {m.nfcn}")
    print(f"{p.name[:28]:28} n={p.dim} start<=0: {(p.x0<=0).sum()} (zero {(p.x0==0).sum()}, negative {(p.x0<0).sum()}) best {p.fbest:.5g} | " + " | ".join(row))
for k, (v, s, c) in tot.items(): print(k, "valid", v, "at lowest", s, "median calls", np.median(c), "n", len(c))
