"""Requests that only need a look at the API."""
import inspect, scipy, scipy.optimize as o
print(scipy.__version__)
has = lambda f, p: p in inspect.signature(f).parameters
print('22872 least_squares constraints', has(o.least_squares, 'constraints')); print('22414 lsq_linear x0', has(o.lsq_linear, 'x0'))
print('23079 NonlinearConstraint args', has(o.NonlinearConstraint, 'args')); print('12291 least_squares absolute cost tolerance', [p for p in inspect.signature(o.least_squares).parameters if 'tol' in p])
print('7766 check_grad', inspect.signature(o.check_grad)); print('18925 curve_fit', inspect.signature(o.curve_fit))
print('14542 BFGS options', list(inspect.signature(o._optimize._minimize_bfgs).parameters)); print('15179 SLSQP options', list(inspect.signature(o._slsqp_py._minimize_slsqp).parameters))
print('7047 TNC', list(inspect.signature(o._tnc._minimize_tnc).parameters)); print('14046 strategies', [n for n in dir(o) if 'BFGS' in n or n == 'SR1'])
print('1477/13480/21184 names', [n for n in dir(o) if any(k in n.lower() for k in ('bobyqa', 'quadprog', 'qp', 'cobyqa', 'coord'))])
