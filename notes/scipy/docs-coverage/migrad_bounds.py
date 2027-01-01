"""MIGRAD on the convex quadratic functions inside a box of lbfgsb_stall.py: valid, but far from the minimum."""
from iminuit import Minuit
from lbfgsb_stall import minimum, problem

for seed in (1589, 295, 337, 1242, 978, 1203):
    f, g, A, c, lo, up, x0 = problem(seed, 3, quartic=False)
    low = f(minimum(A, c, lo, up))
    m = Minuit(f, x0)
    m.limits = list(zip(lo, up))
    m.migrad()
    first = m.valid, m.fval - low, m.fmin.edm
    m.migrad()
    print(f"seed {seed}: valid {first[0]}, {first[1]:.3g} above the minimum, EDM {first[2]:.1g}; second MIGRAD: {m.fval - low:.2g} above")
