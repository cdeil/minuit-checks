import numpy as np
from iminuit import Minuit
def gcc(m):
    free = [p for p in m.parameters if not m.fixed[p]]
    c = m.covariance[free] if len(free) > 1 else np.atleast_2d(m.covariance[free[0], free[0]])
    c = np.asarray(c)
    return np.sqrt(np.clip(1 - 1 / (np.diag(c) * np.diag(np.linalg.inv(c))), 0, 1))
rng = np.random.default_rng(3)
worst = {False: 0, True: 0}
for lim in (False, True):
    for k in range(200):
        n = rng.integers(2, 6); a = rng.normal(size=(n, n)); h = a @ a.T + 0.05 * np.eye(n)
        x0 = rng.uniform(-0.8, 0.8, n)
        m = Minuit(lambda x: (x - x0) @ h @ (x - x0), np.zeros(n))
        if lim: m.limits = (-1, 1)
        m.migrad(); m.hesse()
        if m._last_state.globalcc is None or not m.accurate: continue
        worst[lim] = max(worst[lim], np.max(np.abs(gcc(m) - m._last_state.globalcc)))
print("largest difference Minuit2 (internal covariance) - NumPy (external m.covariance):", {("limits" if k else "no limits"): f"{v:.1e}" for k, v in worst.items()})
i = np.linalg.inv([[1, .6, .6], [.6, 1, 0], [.6, 0, 1]])
m = Minuit(lambda a, b, c, d: np.array([a, c, d]) @ i @ np.array([a, c, d]) + b**2, 1, 2, 1, 1); m.fixed["b"] = True; m.migrad(); m.hesse()
print("fixed parameter in the middle", gcc(m), m._last_state.globalcc)
# a parameter at its limit
m = Minuit(lambda x, y: (x + y - 3) ** 2 + (x - y) ** 2 / 10, 0.5, 0.5); m.limits["x"] = (0, 1); m.migrad(); m.hesse()
print("x at its limit", dict(zip("xy", m.values)), "cc", m._last_state.globalcc, "correlation\n", m.covariance.correlation())
