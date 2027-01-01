"""Fit problems with gradient and Hessian, in the form f(array)."""
import numpy as np

def numhess(g, x):
    x = np.asarray(x, float); n = len(x); h = np.empty((n, n))
    for i in range(n):
        d = 1e-5 * max(abs(x[i]), 1e-3); e = np.zeros(n); e[i] = d
        h[i] = (np.asarray(g(x + e)) - np.asarray(g(x - e))) / (2 * d)
    return 0.5 * (h + h.T)

def lsq(model, jac, t, y, s):
    f = lambda p: float(np.sum(((y - model(t, p)) / s) ** 2))
    g = lambda p: -2 * jac(t, p) @ ((y - model(t, p)) / s**2)
    return f, g

P = {}
def add(name, f, g, x0, up=1.0, limits=None):
    P[name] = dict(f=f, g=g, h=lambda x, g=g: numhess(g, x), x0=np.array(x0, float), up=up, limits=limits)

rng = np.random.default_rng(1)
H2 = np.array([[2.0, 1.9], [1.9, 2.0]])
add("quad2", lambda p: float(0.5 * (p - 1) @ H2 @ (p - 1)), lambda p: H2 @ (p - 1), [3, -2])
add("rosen", lambda p: float(100 * (p[1] - p[0] ** 2) ** 2 + (1 - p[0]) ** 2),
    lambda p: np.array([-400 * p[0] * (p[1] - p[0] ** 2) - 2 * (1 - p[0]), 200 * (p[1] - p[0] ** 2)]), [-1.2, 1])
t = np.linspace(0, 5, 40)
mexp = lambda t, p: p[0] * np.exp(-p[1] * t) + p[2]
jexp = lambda t, p: np.array([np.exp(-p[1] * t), -p[0] * t * np.exp(-p[1] * t), np.ones_like(t)])
y = mexp(t, [10, 1, 2]) + rng.normal(0, 0.3, 40)
add("exp3", *lsq(mexp, jexp, t, y, 0.3), [8, 0.5, 1])
# the same with badly scaled parameters: amplitude in 1e4, decay in 1e-5
sc = np.array([1e4, 1e-5, 1.0])
ms = lambda t, p: mexp(t, p / sc); js = lambda t, p: jexp(t, p / sc) / sc[:, None]
add("exp3scaled", *lsq(ms, js, t, y, 0.3), [8e4, 0.5e-5, 1])
# Gaussian peak on a linear background, 5 parameters
x = np.linspace(0, 1, 50)
mp = lambda x, p: p[0] * np.exp(-0.5 * ((x - p[1]) / p[2]) ** 2) + p[3] + p[4] * x
def jp(x, p):
    z = (x - p[1]) / p[2]; e = np.exp(-0.5 * z * z)
    return np.array([e, p[0] * e * z / p[2], p[0] * e * z * z / p[2], np.ones_like(x), x])
yp = rng.poisson(mp(x, [100, 0.4, 0.08, 50, 30])).astype(float)
add("peak5", *lsq(mp, jp, x, yp, np.sqrt(yp)), [80, 0.45, 0.1, 40, 10])
# polynomial with 10 correlated parameters
V = np.vander(np.linspace(-1, 1, 60), 10, increasing=True).T
yv = np.sin(3 * np.linspace(-1, 1, 60)) + rng.normal(0, 0.1, 60)
add("poly10", *lsq(lambda t, p: p @ V, lambda t, p: V, None, yv, 0.1), np.zeros(10))
# unbinned likelihood: Gaussian signal fraction on uniform background, errordef 0.5
ev = np.concatenate([rng.normal(0.5, 0.05, 300), rng.uniform(0, 1, 700)])
def pdfs(p):
    z = (ev - p[1]) / p[2]; n = np.exp(-0.5 * z * z) / (np.sqrt(2 * np.pi) * p[2]); return z, n, p[0] * n + 1 - p[0]
def nll(p): return float(-np.sum(np.log(pdfs(p)[2])))
def gnll(p):
    z, n, d = pdfs(p)
    return -np.array([np.sum((n - 1) / d), np.sum(p[0] * n * z / p[2] / d), np.sum(p[0] * n * (z * z - 1) / p[2] / d)])
add("nll3", nll, gnll, [0.4, 0.45, 0.07], up=0.5, limits=[(0, 1), (0, 1), (0.01, 0.5)])
