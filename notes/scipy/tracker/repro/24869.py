"""find_root with a function that closes over a parameter array: default, index trick, preserve_shape."""
import numpy as np, scipy
from scipy.optimize import elementwise
print("scipy", scipy.__version__)
p0 = np.ones((2, 3)); p1 = np.array([[5., 5., 1.], [5., 5., 1.]]); p2 = np.zeros((2, 3))
def g(x, a, b, c):
    return 1. - a*x**b - c
lo, hi = np.zeros(3), np.full(3, 3.)
def run(name, *args, **kw):
    try:
        r = elementwise.find_root(*args, **kw)
        print(name, "x", r.x, "success", r.success)
    except Exception as e:
        print(name, type(e).__name__, e)
run("closure", lambda x: g(x, p0, p1, p2).sum(axis=0), (lo, hi))
run("index in args", lambda x, i: g(x, p0[:, i], p1[:, i], p2[:, i]).sum(axis=0), (lo, hi), args=(np.arange(3),))
run("preserve_shape", lambda x: g(x, p0[..., None], p1[..., None], p2[..., None]).sum(axis=0), (lo, hi), preserve_shape=True)
print("doc of find_root names preserve_shape:", "preserve_shape" in elementwise.find_root.__doc__)
