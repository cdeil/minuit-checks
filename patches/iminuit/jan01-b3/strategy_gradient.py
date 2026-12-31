"""Calls and result of one MIGRAD run by strategy level and supplied gradient."""
import numpy as np
from iminuit import Minuit

rng = np.random.default_rng(1)


def quadratic(n, rho=0.5):
    h = np.full((n, n), rho) + (1 - rho) * np.eye(n)
    h = np.linalg.inv(h)
    x0 = np.arange(1, n + 1) / n
    return (lambda x: (x - x0) @ h @ (x - x0)), (lambda x: 2 * h @ (x - x0)), np.zeros(n), 0.0


def quartic():
    f = lambda x: (x[0] - 3) ** 4 + 5 * (x[1] + 1) ** 2
    g = lambda x: np.array([4 * (x[0] - 3) ** 3, 10 * (x[1] + 1)])
    return f, g, np.ones(2), 0.0


def rosenbrock():
    f = lambda x: (1 - x[0]) ** 2 + 100 * (x[1] - x[0] ** 2) ** 2
    g = lambda x: np.array([-2 * (1 - x[0]) - 400 * x[0] * (x[1] - x[0] ** 2), 200 * (x[1] - x[0] ** 2)])
    return f, g, np.array([-1.2, 1.0]), 0.0


def expo():
    # binned Poisson counts, exponential with amplitude and slope
    t = np.linspace(0, 3, 30)
    n = rng.poisson(50 * np.exp(-0.7 * t))
    def f(x):
        mu = x[0] * np.exp(-x[1] * t)
        return 2 * np.sum(mu - n * np.log(mu))
    def g(x):
        e = np.exp(-x[1] * t); mu = x[0] * e
        r = 2 * (1 - n / mu)
        return np.array([np.sum(r * e), np.sum(-r * mu * t)])
    m = Minuit(f, (50, 0.7)); m.strategy = 2; m.tol = 1e-4; m.migrad()
    return f, g, np.array([20.0, 1.5]), m.fval


problems = {"quadratic-2": quadratic(2), "quadratic-10": quadratic(10), "quartic": quartic(),
            "rosenbrock": rosenbrock(), "poisson-exp": expo()}
kinds = {"none": None, "correct": lambda g: g, "doubled": lambda g: lambda x: 2 * np.asarray(g(x)),
         "halved": lambda g: lambda x: 0.5 * np.asarray(g(x)),
         "zero": lambda g: lambda x: np.zeros(len(x)), "one-comp-zero": lambda g: lambda x: np.asarray(g(x)) * np.r_[0, np.ones(len(x) - 1)],
         "sign": lambda g: lambda x: -np.asarray(g(x))}
for iterate in (1, 5):
    print(f"\niterate={iterate}\nproblem        gradient       | strategy: valid accurate nfcn/ngrad  fval-fmin  edm")
    for pn, (f, g, x0, fmin) in problems.items():
        for kn, k in kinds.items():
            row = []
            for s in (0, 1, 2):
                m = Minuit(f, x0, grad=k(g) if k else None)
                m.strategy = s
                m.migrad(iterate=iterate)
                row.append(f"{s}: {'V' if m.valid else '-'}{'A' if m.accurate else '-'} {m.nfcn:4d}/{m.ngrad:<3d} {m.fval - fmin:8.1e} {m.fmin.edm:8.1e}")
            print(f"{pn:14s} {kn:14s} | " + " | ".join(row))

print("\nCalls against number of parameters (correlated quadratic, rho=0.5, and extended rosenbrock)")
def chain(n):
    f = lambda x: np.sum(100 * (x[1:] - x[:-1] ** 2) ** 2 + (1 - x[:-1]) ** 2)
    return f
for n in (2, 5, 10, 20, 40):
    f, g, x0, _ = quadratic(n)
    out = []
    for s in (0, 1, 2):
        for gg in (None, g):
            m = Minuit(f, x0, grad=gg); m.strategy = s; m.migrad(iterate=1)
            e = np.array(m.errors)
            out.append(f"s{s}{'g' if gg else ' '} {m.nfcn:5d}/{m.ngrad:<3d} err {e.min():.3f}-{e.max():.3f} {'A' if m.accurate else '-'}")
    print(n, " | ".join(out))
for n in (5, 10, 20, 40):
    f = chain(n); out = []
    for s in (0, 1, 2):
        m = Minuit(f, np.full(n, 0.5)); m.strategy = s; m.migrad(iterate=1, ncall=10**6)
        out.append(f"s{s} {m.nfcn:6d} V={m.valid} f={m.fval:.1e}")
    print("rosen", n, " | ".join(out))
