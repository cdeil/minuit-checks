"""Shapes that find_minimum and find_root pass to the function for scalar input."""
import scipy
from scipy.optimize import elementwise
print("scipy", scipy.__version__)
shapes = []
def f(x):
    shapes.append(x.shape)
    return (x - 0.6)**2
elementwise.find_minimum(f, [-10., 0., 10.])
print("find_minimum", shapes[:6])
def g(x):
    shapes.append(x.shape)
    return x - 0.6
shapes.clear()
elementwise.find_root(g, [-10., 10.])
print("find_root", shapes[:6])
try:
    shapes.clear()
    elementwise.find_minimum(f, [-10., 0., 10.], preserve_shape=True)
    print("find_minimum preserve_shape=True", shapes[:6])
except TypeError as e:
    print("preserve_shape:", e)
