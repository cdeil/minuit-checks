"""gh-18161: the step for the derivative at x=0 ignores diff_step and x_scale."""
import numpy as np, scipy
from scipy.optimize import least_squares
print(scipy.__version__)
for x0 in (0., 1e-6, 1.):
    xs = []
    least_squares(lambda x: (xs.append(float(x[0])), x - 3)[1], [x0], diff_step=[0.1], x_scale=[1.0])
    print('x0', x0, 'first step', xs[1] - xs[0])
