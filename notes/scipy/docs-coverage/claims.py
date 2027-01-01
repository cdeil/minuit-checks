"""Checks statements of the scipy.optimize documentation by running them."""
import warnings, io, contextlib
import numpy as np, scipy
from scipy.optimize import *
from scipy.optimize import _numdiff, rosen, rosen_der, rosen_hess, rosen_hess_prod
from scipy.sparse import csr_array
from scipy.sparse.linalg import aslinearoperator
print('SciPy', scipy.__version__, 'NumPy', np.__version__)
def run(f, *a, **k):
    with warnings.catch_warnings(record=True) as w, contextlib.redirect_stdout(io.StringIO()) as s:
        warnings.simplefilter('always')
        try: r = f(*a, **k)
        except BaseException as e: r = f'{type(e).__name__}: {str(e)[:110]}'
    return r, sorted({f'{i.category.__name__}: {str(i.message)[:90]}' for i in w}), s.getvalue()
def short(r): return r if isinstance(r, str) else ('ok' if r.success else f'status {r.status}: {r.message}')
ALL = 'Nelder-Mead Powell CG BFGS Newton-CG L-BFGS-B TNC COBYLA COBYQA SLSQP trust-constr dogleg trust-ncg trust-krylov trust-exact'.split()
NEEDJ = {'Newton-CG','dogleg','trust-ncg','trust-krylov','trust-exact'}; NEEDH = NEEDJ-{'Newton-CG'}
x0 = np.array([0.8, 0.9])
def args(m):
    k = {}
    if m in NEEDJ: k['jac'] = rosen_der
    if m in NEEDH: k['hess'] = rosen_hess
    return k
print('\n# 1 finite_diff_rel_step: h = rel_step*sign(x)*max(1,|x|)?')
for m in ['CG','BFGS','L-BFGS-B','TNC','SLSQP','trust-constr']:
    pts = []
    def f(x): pts.append(x.copy()); return float((x[0]-2)**2)
    run(minimize, f, [1e-3], jac='2-point', method=m, options={'finite_diff_rel_step': 1e-4})
    print(f'  {m:13s} x=1e-3, rel_step=1e-4: step used {pts[1][0]-1e-3:.3g}, documented 1e-4')
print('\n# 2 generic options maxiter, disp; result fields')
for m in ALL:
    r, w, s = run(minimize, rosen, x0, method=m, options={'maxiter': 3, 'disp': True}, **args(m))
    print(f'  {m:13s} {short(r)[:70]:70s} printed {len(s):5d} chars', w)
for m in ALL:
    r, w, s = run(minimize, rosen, x0, method=m, **args(m))
    print(f'  {m:13s}', ' '.join(sorted(r.keys())))
print('\n# 3 tol: which options are set')
for m in ALL:
    r, w, s = run(minimize, rosen, x0, method=m, tol=1e-3, **args(m))
    print(f'  {m:13s}', short(r)[:60], w)
print('\n# 4 hess: callable returning sparse / LinearOperator; "2-point"; BFGS()')
for m in sorted(NEEDJ|{'trust-constr'}):
    for n, h in [('array', rosen_hess), ('sparse', lambda x: csr_array(rosen_hess(x))), ('LinOp', lambda x: aslinearoperator(rosen_hess(x))), ('2-point','2-point'), ('BFGS', BFGS())]:
        r, w, s = run(minimize, rosen, x0, method=m, jac=rosen_der, hess=h)
        ok = not isinstance(r, str) and r.success and np.allclose(r.x, 1, atol=1e-3)
        print(f'  {m:13s} {n:8s}', 'right' if ok else short(r)[:110])
print('\n# 5 hess and hessp both given: is hessp ignored?')
for m in ['Newton-CG','trust-ncg','trust-krylov','trust-constr']:
    c = [0, 0]
    def h(x): c[0] += 1; return rosen_hess(x)
    def hp(x, p): c[1] += 1; return rosen_hess_prod(x, p)
    run(minimize, rosen, x0, method=m, jac=rosen_der, hess=h, hessp=hp)
    print(f'  {m:13s} calls of hess {c[0]}, of hessp {c[1]}')
print('\n# 6 Newton-CG xtol: average relative error?')
for s in (1., 1e6):
    f = lambda x: float(np.sum((x/s-1)**4)); g = lambda x: 4*(x/s-1)**3/s; h = lambda x: np.diag(12*(x/s-1)**2)/s**2
    r = run(minimize, f, np.full(2, 3*s), jac=g, hess=h, method='Newton-CG', options=dict(xtol=1e-3))[0]
    print(f'  scale {s:g}: nit {r.nit}, {short(r)}, relative distance {abs(r.x[0]/s-1):.2g}')
print('\n# 7 TNC ftol < 0')
for ft in (-1, 0, 1.4901161193847656e-08):
    r = run(minimize, lambda x: 1e-4*rosen(x), [-1.2, 1], jac=lambda x: 1e-4*rosen_der(x), method='TNC', options=dict(ftol=ft, maxfun=5000, gtol=0, xtol=0))[0]
    print(f'  ftol={ft}: nfev {r.nfev}, {short(r)} {r.message}, f {r.fun:.3g}')
r, w, s = run(minimize, rosen, x0, method='TNC', options=dict(offset=1.0)); print('  offset=1.0 (float):', short(r))
r, w, s = run(fmin_tnc, lambda x: None, [1., 2.]); print('  fmin_tnc, function returns None:', r)
r, w, s = run(fmin_tnc, rosen, [1., 2.], rosen_der, bounds=[(3, 2), (0, 1)]); print('  fmin_tnc infeasible bounds:', r)
print('\n# 8 trust-constr')
import inspect
from scipy.optimize._trustregion_constr.minimize_trustregion_constr import _minimize_trustregion_constr as tc
print('  disp default', inspect.signature(tc).parameters['disp'].default)
r, w, s = run(minimize, rosen, [-1.2, 1], method='trust-constr', options=dict(maxiter=3)); print('  maxiter=3, nfev', r.nfev, 'status', r.status, r.message)
r, w, s = run(minimize, rosen, [-1.2, 1], method='trust-constr', jac=rosen_der, hess=rosen_hess, constraints=LinearConstraint([[1, 2]], -np.inf, 100), options=dict(gtol=1e-3))
print('  inequality, gtol=1e-3: status', r.status, 'barrier_parameter', r.barrier_parameter, 'barrier_tol 1e-8')
r, w, s = run(minimize, lambda x: (x[0]-3)**2, [0.], method='trust-constr', constraints=LinearConstraint([[1]], -np.inf, 1)); print('  upper bound active, v =', r.v)
r, w, s = run(minimize, rosen, [-1.2, 1], method='trust-constr', callback=lambda xk, st: [1]); print('  callback returns a true value:', r.nit, r.status, r.message)
r, w, s = run(minimize, rosen, [-1.2, 1], method='trust-constr', callback=lambda xk: None); print('  callback(xk):', short(r))
nc = NonlinearConstraint(lambda x: [x[0]**2+x[1]], -np.inf, 1, finite_diff_jac_sparsity=[[1, 1]])
r, w, s = run(minimize, rosen, [-1.2, 1], method='trust-constr', constraints=nc); print('  finite_diff_jac_sparsity:', short(r), type(r.jac[0]).__name__)
print('\n# 9 constraints: dictionary and object for every method')
d = {'type': 'ineq', 'fun': lambda x: 1-x[0]-x[1], 'jac': lambda x: (J.append(1), np.array([[-1., -1.]]))[1]}
for m in ['COBYLA','COBYQA','SLSQP','trust-constr']:
    J = []
    r, w, s = run(minimize, rosen, [0., 0.], method=m, constraints=d)
    r2, w2, s2 = run(minimize, rosen, [0., 0.], method=m, constraints=LinearConstraint([[1, 1]], -np.inf, 1))
    print(f'  {m:13s} dict {short(r)[:30]} {r.fun:.5f}, calls of jac {len(J)}; LinearConstraint {short(r2)[:30]} {r2.fun:.5f}', w, w2)
print('\n# 10 SLSQP ftol and the gradient of the Lagrangian')
r = minimize(lambda x: 1e-4*(x[0]-5)**4, [0.], method='SLSQP', jac=lambda x: 4e-4*(x-5)**3); print('  gradient', r.jac, 'ftol 1e-6', r.message, 'x', r.x)
print('\n# 11 minimize_scalar disp=1')
for m in ['brent', 'golden', 'bounded']:
    k = dict(bounds=(-1, 3)) if m == 'bounded' else {}
    print(f'  {m}:', repr(run(minimize_scalar, lambda x: (x-1)**2, method=m, options=dict(disp=1), **k)[2][:60]))
o = {'disp': True}; run(minimize_scalar, lambda x: (x-1)**2, options=o); print('  user dict after the call', o)
r = minimize_scalar(lambda x: (x-1)**2); print('  status in result of brent:', 'status' in r)
print('\n# 12 line_search')
print('  new_slope:', line_search(rosen, rosen_der, np.array([1.8, 1.7]), np.array([-1., -1.]))[5])
f = lambda x: float(-x[0]); g = lambda x: np.array([-1.])
print('  no Wolfe point, f=-x:', run(line_search, f, g, np.array([0.]), np.array([1.]))[:2])
print('  same, amax=2:', run(line_search, f, g, np.array([0.]), np.array([1.]), amax=2)[:2])
f = lambda x: float((x[0]-1)**2); g = lambda x: 2*(x-1)
print('  ascent direction:', run(line_search, f, g, np.array([2.]), np.array([1.]))[:2])
print('  alpha1 == 0 (old_old_fval == f0):', run(line_search, f, g, np.array([2.]), np.array([-1.]), None, 1.0, 1.0)[:2])
print('\n# 13 least_squares')
fl = lambda x: np.array([x[0]-1, x[1]-2, x[0]*x[1]]); x2 = [1., 1.]
print('  lm with jac_sparsity:', run(least_squares, fl, x2, method='lm', jac_sparsity=np.ones((3, 2)))[0])
r = least_squares(fl, x2); print('  grad shape', r.grad.shape, '(m, n) =', r.jac.shape)
def L(z): t = 1+z; return [np.log1p(z), 1/t, -1/t**2]
print('  loss returns a list:', run(least_squares, fl, x2, loss=L)[0] if isinstance(run(least_squares, fl, x2, loss=L)[0], str) else 'works')
print('  Bounds(0, 10) for two parameters:', short(run(least_squares, fl, x2, bounds=Bounds(0, 10))[0]))
print('  curve_fit the same:', run(curve_fit, lambda x, a, b: a*x+b, [1., 2, 3], [1., 2, 4], bounds=Bounds(0, 10))[0])
print('  workers=2:', short(run(least_squares, rosen_ls := (lambda x: np.array([10*(x[1]-x[0]**2), 1-x[0]])), x2, workers=2)[0]))
print('\n# 14 curve_fit p0')
p = []
run(curve_fit, lambda x, a, b: (p.append((a, b)), a*x+b)[1], [1., 2, 3], [1., 2, 4], bounds=([0, 5], [3, np.inf])); print('  p0=None with bounds ([0,5],[3,inf]): first parameters', p[0])
print('  trf, 2 data points, 3 parameters:', run(curve_fit, lambda x, a, b, c: a*x*x+b*x+c, [1., 2], [1., 2], method='trf')[0])
c = leastsq(lambda p: p-1, [0.], full_output=True)[1]; print('\n# 15 leastsq cov_x for S=(p-1)^2, second derivative 2: cov_x =', c)
print('\n# 16 unknown jac string'); r, w, s = run(minimize, rosen, x0, jac='3point'); print('  jac="3point":', short(r), w, 'nfev', r.nfev)
r, w, s = run(minimize, rosen, x0, method='Nelder-Mead', jac=rosen_der); print('  jac with Nelder-Mead:', w)
print('\n# 17 callback in TNC'); 
def cb(x): raise StopIteration
for m in ALL: print(f'  {m:13s} StopIteration:', *(lambda r: (r,) if isinstance(r, str) else (r.status, r.success, r.message))(run(minimize, rosen, [-1.2, 1], method=m, callback=(lambda xk, s=None: cb(xk)) if m != 'trust-constr' else (lambda xk, state: cb(xk)), **args(m))[0]))
