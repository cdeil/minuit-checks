"""SLSQP with bounds: wrong step, false success or "incompatible" constraints if the gradient is large."""
import numpy as np
import scipy
from scipy.optimize import minimize

print("SciPy", scipy.__version__)
print("f = g.x + x.x/2 in the box [-0.5, 0.5]^n, exact solution clip(-g), 40 problems each")
for size in (1e2, 1e3, 1e4, 1e5, 1e6, 1e8):
    status, worst = [], 0.0
    for seed in range(40):
        rng = np.random.default_rng(seed)
        n = int(rng.integers(2, 11))
        g = rng.normal(size=n) * size
        r = minimize(lambda x: g @ x + 0.5 * x @ x, rng.uniform(-0.5, 0.5, n), jac=lambda x: g + x, bounds=[(-0.5, 0.5)] * n, method="SLSQP")
        status.append(r.status)
        if r.success:
            worst = max(worst, np.abs(r.x - np.clip(-g, -0.5, 0.5)).max())
    print(f"gradient {size:.0e}: success {status.count(0)}, status 4 {status.count(4)}, largest error of x with success {worst:.1e}")

print("binned likelihood fit, Gaussian peak on a flat background, 3 parameters of order 1, bounds")
c = np.linspace(0.05, 9.95, 100)
for events in (1e4, 1e5, 1e6, 1e7, 1e8):
    def model(p):
        z = (c - p[1]) / p[2]
        peak = np.exp(-0.5 * z**2) / np.sqrt(2 * np.pi) / p[2] * 0.1
        return events * (p[0] * peak + (1 - p[0]) * 0.01), events * np.array([peak - 0.01, p[0] * peak * z / p[2], p[0] * peak * (z**2 - 1) / p[2]])
    y = np.random.default_rng(1).poisson(model([0.2, 5, 0.5])[0])
    nll = lambda p: float(np.sum(model(p)[0] - y * np.log(model(p)[0])))
    jac = lambda p: model(p)[1] @ (1 - y / model(p)[0])
    r = minimize(nll, [0.4, 5.5, 0.8], jac=jac, bounds=[(0.01, 0.99), (2, 8), (0.1, 3)], method="SLSQP")
    print(f"{events:.0e} events: success {r.success}, status {r.status}, nfev {r.nfev}, f - f(truth) = {r.fun - nll([0.2, 5, 0.5]):.4g}, x = {np.round(r.x, 4)}")
