"""How often does an unbinned fit visit a negative density, and is the reported result affected?"""
import warnings, numpy as np
from iminuit import Minuit, cost
warnings.simplefilter("ignore")
def study(label, gen, pdf, start, limits):
    tot = visited = valid_nan = far = 0; first = None
    for seed in range(300):
        r = np.random.default_rng(seed); x = gen(r)
        c = cost.UnbinnedNLL(x, pdf); hits = [0]
        def f(*a):
            v = c(*a); hits[0] += not np.isfinite(v); return v
        m = Minuit(f, *start); m.errordef = 0.5 * 2; m.migrad()
        ref = Minuit(c, *start); ref.limits = limits; ref.migrad()
        tot += 1
        if hits[0]:
            visited += 1; valid_nan += m.valid
            if m.valid and m.fval - ref.fval > 0.1: far += 1; first = first or (seed, m.fval - ref.fval)
    print(f"{label:28s} fits {tot} visited nan {visited} of those valid {valid_nan} and >0.1 above limited fit {far} {first}")
g = lambda x, m, s: np.exp(-0.5 * ((x - m) / s) ** 2) / (np.sqrt(2 * np.pi) * s)
study("normal s0=1, true 0.1", lambda r: r.normal(0, 0.1, 100), g, (0.0, 1.0), [(None, None), (1e-6, None)])
study("normal s0=3, true 1", lambda r: r.normal(1, 1, 100), g, (0.0, 3.0), [(None, None), (1e-6, None)])
lin = lambda x, a: 0.5 * (1 + a * x)
def gl(r):
    u = r.uniform(-1, 1, 400); return u[r.uniform(0, 1.95, 400) < 1 + 0.95 * u]
study("linear, true a=0.95", gl, lin, (0.0,), [(-1, 1)])
