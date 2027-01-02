# differential_evolution: repeated evaluation of a population without a feasible member
import numpy as np, scipy
from scipy.optimize import differential_evolution as de, NonlinearConstraint, rosen
from scipy.optimize._differentialevolution import DifferentialEvolutionSolver as S
print("scipy", scipy.__version__)
for name, half in (("strip 1e-2", 1e-2), ("strip 1e-3", 1e-3), ("never", -1)):
  for upd in ("immediate", "deferred"):
    c = [0]
    def g(x): c[0] += 1; return abs(x[0] - 0.123) + abs(x[1] - 0.7) + abs(x[2] - .3)
    r = de(rosen, [(0, 5)] * 3, rng=3, constraints=NonlinearConstraint(g, -np.inf, half), polish=False, maxiter=60, tol=1e-8, updating=upd)
    print(name, upd, "nit", r.nit, "nfev", r.nfev, "constraint calls", c[0], "x", r.x, "fun", repr(r.fun))
c = [0]
def f(x): c[0] += 1; return np.inf
r = de(f, [(0, 5)] * 2, rng=3, polish=False, maxiter=10, popsize=5); print("always inf: nit", r.nit, "nfev", r.nfev, "calls", c[0])
s = S(rosen, [(0, 5)] * 3, rng=3, polish=False); next(s); s.init_population_lhs(); print("private: step, new population, step ->", next(s)[1], "nfev", s._nfev)
r = de(rosen, [(0, 5)] * 3, rng=3); print("ordinary", r.nit, r.nfev, r.fun)
