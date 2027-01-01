"""gh-17648: the SLSQP callback gets the first trial point of the line search, not the accepted point."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
xs, gr = [], []
fun = lambda x: float(x[0]**8)
r = minimize(fun, [(100/8)**(1/7)], jac=lambda x: (gr.append(float(x[0])), 8*x**7)[1], method='SLSQP', callback=lambda x: xs.append(float(x[0])))
print('x0', gr[0], 'f', fun([gr[0]]))
print('callback points  ', np.round(xs[:4], 4), 'f', [f'{fun([x]):.3g}' for x in xs[:4]])
print('gradient points  ', np.round(gr[:4], 4), 'f', [f'{fun([x]):.3g}' for x in gr[:4]])
