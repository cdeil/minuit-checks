"""gh-26386: line_search with c1 near c2 raises ValueError from _cubicmin; also random polynomials and NaN."""
import numpy as np, warnings, timeit
from scipy.optimize import line_search, minimize, rosen, rosen_der
from scipy.optimize._linesearch import _cubicmin, _quadmin
warnings.simplefilter("ignore")
f = lambda x: x[0]**4; g = lambda x: 4*x**3
for c1, c2 in ((.4, .9), (.8, .9), (.1, .2)):
    for x in (1.5, 5., 50.):
        x = np.array([x])
        try: print(c1, c2, x[0], line_search(f, g, x, -g(x), c1=c1, c2=c2)[0])
        except Exception as e: print(c1, c2, x[0], type(e).__name__, e)
r = np.random.default_rng(0); bad = {}; n = 20000
for i in range(n):
    c = r.normal(size=5)*10**r.uniform(-3, 3, 5); x0 = r.normal(0, 3, 1)
    F = lambda x: np.polyval(c, x[0]) + np.exp(min(abs(x[0]), 50)); G = lambda x: np.atleast_1d(np.polyval(np.polyder(c), x[0]) + np.sign(x[0])*np.exp(min(abs(x[0]), 50))*(abs(x[0]) < 50))
    c1 = r.uniform(.001, .5)
    try: a = line_search(F, G, x0, -G(x0), c1=c1, c2=.9)[0]; k = "None" if a is None else "step"
    except Exception as e: k = type(e).__name__+": "+str(e)
    bad[k] = bad.get(k, 0)+1
print("random problems", bad)
for args in ((0., 1., -1., 0., 2., 1., 3.), (0., 1., -1., 1., np.nan, 2., 3.), (0., 1., -1., 1., 1e308, 2., -1e308), (0., 1., -1., 1., .5, 1., .5), (0., 0., 0., 1., 0., 2., 0.)):
    for T in (float, np.float64):
        try: k = _cubicmin(*map(T, args))
        except Exception as e: k = type(e).__name__
        try: q = _quadmin(*map(T, args[:5]))
        except Exception as e: q = type(e).__name__
        print("cubic/quad", T.__name__, args, k, q)
a = tuple(map(np.float64, (0, 1, -1, 1, 1.5, 2, 4)))
print("time _cubicmin us", min(timeit.repeat(lambda: _cubicmin(*a), number=20000, repeat=5))/20000*1e6)
