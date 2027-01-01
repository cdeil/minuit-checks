# gh-26886: differential_evolution with integrality returns an integer outside the bounds
import scipy
from scipy.optimize import differential_evolution
print("scipy", scipy.__version__)
for hi in (1.99, 1.5, 1.4, 1.0):
    seen = set()
    def f(x):
        seen.add(float(x[0])); return 100 * (x[0] - 1) ** 2
    r = differential_evolution(f, [(1, hi)], integrality=True, init="random", popsize=5, rng=74)
    print(f"bounds [1, {hi}]: x {r.x[0]} fun {r.fun} success {r.success} values tried {sorted(seen)}")
bad = 0
for s in range(100):
    r = differential_evolution(lambda x: -x[0], [(0, 2.9)], integrality=True, rng=s)
    bad += r.x[0] > 2.9
print("maximize x on [0, 2.9], integer, 100 seeds: results above the bound", bad)
