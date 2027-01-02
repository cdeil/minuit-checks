"""gh-9812: the first step of line_search_wolfe1 / scalar_search_wolfe1 may exceed amax."""
import numpy as np, warnings
from scipy.optimize import _linesearch as ls
phi = lambda s: (s-1)**2; der = lambda s: 2*(s-1)
for amax in (1e-3, .3, .5, .9, 1., 2., 50):
    for old in (None, 1.75, 1.0001):
        for c2 in (.5, .9):
            s = ls.scalar_search_wolfe1(phi, der, old_phi0=old, c2=c2, amax=amax)[0]
            feasible = abs(der(min(amax, 1))) <= c2*2
            print(amax, old, c2, "step", s, "" if (s is not None) == feasible else "<-- a valid step exists: %s" % feasible)
f = lambda x: np.sum((x-1)**2); g = lambda x: 2*(x-1)
print("vector form", ls.line_search_wolfe1(f, g, np.zeros(2), np.ones(2), amax=.5, c2=.6)[0])
print("amin>amax-like: amin=.2 amax=.5", ls.scalar_search_wolfe1(phi, der, c2=.5, amin=.2, amax=.5)[0])
