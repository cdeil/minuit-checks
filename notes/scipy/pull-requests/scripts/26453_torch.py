"""PR 26453 with torch and array_api_strict scalars: results, exceptions and warnings of _cubicmin, _quadmin and line_search."""
import hashlib, sys, warnings, collections
import numpy as np, torch, array_api_strict as xps
from scipy.optimize import line_search
from scipy.optimize._linesearch import _cubicmin, _quadmin
torch.set_num_threads(1)
kinds = {
    "float": float, "np.float64": np.float64, "np.float32": np.float32,
    "torch64": lambda v: torch.tensor(v, dtype=torch.float64), "torch32": lambda v: torch.tensor(v, dtype=torch.float32),
    "strict64": lambda v: xps.asarray(v, dtype=xps.float64),
}
def call(fn, *a):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        try:
            r = fn(*a); r = None if r is None else round(float(r), 6)
        except Exception as e:
            r = type(e).__name__
    return r, ",".join(sorted({x.category.__name__ for x in w})) or "-"
# a, fa, fpa, b, fb, c, fc
cases = {
    "ordinary": (0., 1., -1., 1., 1.5, 2., 4.),
    "negative radical": (0.0, 1.0, -1.0, 0.57, 0.45, 1.85, -1.79),
    "b equals a": (0., 1., -1., 0., 1., 2., 3.),
    "b equals c": (0., 1., -1., 1., 2., 1., 2.),
    "no cubic term": (0., 1., -1., 1., 1., 2., 3.),
    "all values equal": (0., 0., 0., 1., 0., 2., 0.),
    "nan value": (0., 1., -1., 1., float("nan"), 2., 3.),
    "inf value": (0., 1., -1., 1., float("inf"), 2., 3.),
    "huge values": (0., 1., -1., 1., 3e38, 2., -3e38),
    "huge values 64": (0., 1., -1., 1., 1e308, 2., -1e308),
    "tiny interval": (0., 1., -1., 1e-200, 1., 2e-200, 1.),
}
print("== _cubicmin and _quadmin: result, warnings shown to the user")
for name, args in cases.items():
    for kind, T in kinds.items():
        a, fa, fpa, b, fb, c, fc = args
        v = [a, T(fa), T(fpa), b, T(fb), c, T(fc)]  # the steps are Python floats, the function values come from the user's arrays
        print(f"{name:18} {kind:10} cubic {call(_cubicmin, *v)} quad {call(_quadmin, *v[:5])}")
print("== line_search on random problems: outcome and warnings, counts")
def problem(r, mk):
    c = [float(v) for v in r.normal(size=5) * 10 ** r.uniform(-3, 3, 5)]
    d = [4 * c[0], 3 * c[1], 2 * c[2], c[3]]
    def horner(co, t):
        s = co[0] * t ** 0
        for k in co[1:]: s = s * t + k
        return s
    def F(x):
        t = x[0]; e = torch.exp(torch.clamp(torch.abs(t), max=50.))
        return horner(c, t) + e
    def G(x):
        t = x[0]; e = torch.exp(torch.clamp(torch.abs(t), max=50.))
        return torch.stack([horner(d, t) + torch.sign(t) * e * (torch.abs(t) < 50)])
    return F, G, mk([float(r.normal(0, 3))])
for label, dtype in (("torch float64", torch.float64), ("torch float32", torch.float32)):
    r = np.random.default_rng(0); out = collections.Counter(); h = hashlib.sha1()
    for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 5000):
        F, G, x0 = problem(r, lambda v: torch.tensor(v, dtype=dtype)); c1 = r.uniform(.001, .5)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            try:
                a = line_search(F, G, x0, -G(x0), c1=c1, c2=.9)[0]; k = "no step" if a is None else "step"; h.update(repr(None if a is None else float(a)).encode())
            except Exception as e:
                k = type(e).__name__; h.update(k.encode())
        cats = ",".join(sorted({x.category.__name__ for x in w if "LineSearchWarning" not in x.category.__name__})) or "-"
        out[(k, cats)] += 1
    print(label, dict(sorted(out.items())), "hash of all steps", h.hexdigest()[:12])
