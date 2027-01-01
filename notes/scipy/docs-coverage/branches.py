"""Runs branches of scipy.optimize that its test suite does not reach."""
import warnings; warnings.simplefilter('ignore')
import numpy as np, scipy, io, contextlib
from scipy.optimize import *
from scipy.optimize import rosen, rosen_der, rosen_hess, rosen_hess_prod
from scipy.sparse import csr_array
from scipy.sparse.linalg import LinearOperator, aslinearoperator
print('SciPy', scipy.__version__)
def t(f):
    try: return f()
    except BaseException as e: return f'{type(e).__name__}: {str(e)[:120]}'
rng = np.random.default_rng(1)
print('\n# A tutorial: constraints at the solution')
x = np.array([.41494531, .17010937]); print('  slack of x0+2x1<=1:', 1-x[0]-2*x[1], ' x0^2+x1<=1:', 1-x[0]**2-x[1], ' x0^2-x1<=1:', 1-x[0]**2+x[1], ' 2x0+x1-1:', 2*x[0]+x[1]-1)
print('\n# B Newton-CG: xtol is absolute')
for s in (1e-6, 1., 1e6):
    st = []
    r = minimize(lambda x: float(np.sum((x/s-1)**4))*1e12*(s if s>1 else 1)**2, np.array([3*s]), jac=lambda x: 4*(x/s-1)**3/s*1e12*(s if s>1 else 1)**2, hess=lambda x: np.diag(12*(x/s-1)**2)/s**2*1e12*(s if s>1 else 1)**2, method='Newton-CG', options=dict(xtol=1e-5, return_all=True))
    print(f'  minimum at {s:g}: success {r.success}, nit {r.nit}, relative error {abs(r.x[0]/s-1):.2g}, last step {abs(r.allvecs[0]-0)[0]:.2g}')
print('\n# C SLSQP gradient at the end')
r = minimize(rosen, [-1.2, 1, -1.2, 1, .5], jac=rosen_der, method='SLSQP'); print('  rosen: success', r.success, 'max |g|', abs(r.jac).max(), 'ftol 1e-6')
print('\n# D line_search with amax: points evaluated')
pts = []
def f(x): pts.append(float(x[0])); return -float(x[0])
print('  ', line_search(f, lambda x: np.array([-1.]), np.array([0.]), np.array([1.]), amax=2)[:3], pts)
print('\n# E trust-krylov / trust-ncg with a quasi-Newton Hessian')
for m in ('trust-ncg', 'trust-krylov'):
    for H in (BFGS, SR1, '2-point'):
        c = {}
        for i in range(200):
            x0 = np.random.default_rng(i).uniform(-2, 2, 2 + i % 4)
            r = t(lambda: minimize(rosen, x0, jac=rosen_der, hess=H if isinstance(H, str) else H(), method=m, options=dict(maxiter=5000)))
            k = r[:40] if isinstance(r, str) else (r.status if not (r.success and abs(rosen_der(r.x)).max() > 1e-3) else 'bad')
            c[k] = c.get(k, 0)+1
        print('  ', m, H if isinstance(H, str) else H.__name__, 'status:', c)
print('\n# F robust loss: trf with bounds against the cost minimised directly')
tt = np.linspace(0, 5, 40); y = 2*np.exp(-.7*tt)+.3+.05*rng.standard_normal(40); y[::9] += 2
res = lambda p: p[0]*np.exp(-p[1]*tt)+p[2]-y
jac = lambda p: np.stack([np.exp(-p[1]*tt), -p[0]*tt*np.exp(-p[1]*tt), np.ones(40)], 1)
rho = dict(huber=lambda z: np.where(z<=1, z, 2*np.sqrt(np.maximum(z,1))-1), soft_l1=lambda z: 2*(np.sqrt(1+z)-1), cauchy=np.log1p, arctan=np.arctan)
for loss, fn in rho.items():
    cost = lambda p: .5*.1**2*np.sum(fn((res(p)/.1)**2))
    out = []
    for b in [(-np.inf, np.inf), ([0, 0, 0], [5, 5, 5]), ([0, 0, .35], [5, 5, 5])]:
        for J in (jac, lambda p: csr_array(jac(p)), lambda p: aslinearoperator(jac(p))):
            r = t(lambda: least_squares(res, [1, 1, .5], jac=J, bounds=b, loss=loss, f_scale=.1, xtol=1e-12, ftol=1e-12, gtol=1e-12))
            ref = min((minimize(cost, r.x+d, method='Nelder-Mead', bounds=Bounds(np.broadcast_to(b[0], 3), np.broadcast_to(b[1], 3)), options=dict(xatol=1e-10, fatol=1e-14, maxiter=5000)).fun for d in (0, .05)), default=0)
            out.append(f'{(r.cost-ref)/ref:.0e}{"" if abs(cost(r.x)-r.cost) < 1e-12 else "cost!"}')
    print('  ', loss, out)
print('\n# G trust-constr: constraint Hessian with some infinite limits')
def con(x): return np.array([x[0]**2+x[1]**2, x[0]**3-x[1], x[1]**2])
def cj(x): return np.array([[2*x[0], 2*x[1]], [3*x[0]**2, -1], [0, 2*x[1]]])
def ch(x, v): return v[0]*2*np.eye(2)+v[1]*np.diag([6*x[0], 0])+v[2]*np.diag([0, 2])
for nm, lb, ub in [('less', -np.inf, [.5, np.inf, .2]), ('less all', -np.inf, [.5, 9, .2]), ('greater', [1.5, -np.inf, .1], np.inf), ('greater all', [1.5, -9, .1], np.inf)]:
    a = [minimize(rosen, [.3, .3], method='trust-constr', jac=rosen_der, hess=rosen_hess, constraints=NonlinearConstraint(con, lb, ub, cj, h)) for h in (ch, BFGS(), lambda x, v: aslinearoperator(ch(x, v)))]
    print('  ', nm, [(r.nit, round(float(r.fun), 8), r.status) for r in a])
print('\n# H trust-constr: StopIteration and tol with inequality constraints')
n = []
def cb(x, s):
    n.append(s.nit)
    if s.nit == 5: raise StopIteration
r = minimize(rosen, [-1.2, 1], method='trust-constr', constraints=LinearConstraint([[1, 1]], -np.inf, 1), callback=cb); print('  callbacks', n, r.status, r.nit, r.message)
for tol in (1e-2, 1e-5): r = minimize(rosen, [-1.2, 1], method='trust-constr', constraints=LinearConstraint([[1, 1]], -np.inf, 1), tol=tol); print('  tol', tol, r.nit, r.status, r.optimality)
r = t(lambda: minimize(rosen, [-1.2, 1], method='trust-constr', constraints=[{'type':'ineq','fun':lambda x: 1-x[0]-x[1],'jac':lambda x: [-1, -1]}])); print('  dict with jac, no args:', r if isinstance(r, str) else r.fun)
print('\n# I singular Jacobian of the constraints, sparse')
for A in ([[1, 1], [1, 1]], [[1, 1], [2, 2]]):
    for sp in (False, True):
        r = t(lambda: minimize(rosen, [-1.2, 1], method='trust-constr', constraints=LinearConstraint(csr_array(np.array(A, float)) if sp else A, np.sum(A, 1)/2, np.sum(A, 1)/2))); print('  ', A, sp, r if isinstance(r, str) else (r.x, r.status, r.constr_violation))
print('\n# J SLSQP with a sparse LinearConstraint and a sparse Jacobian')
for c in (LinearConstraint(csr_array([[1., 1.]]), -np.inf, 1), LinearConstraint(csr_array([[1., 1.]]), 1, 1), NonlinearConstraint(lambda x: [x[0]**2+x[1]], 1, 1, jac=lambda x: csr_array([[2*x[0], 1.]]))):
    r = t(lambda: minimize(rosen, [-1.2, 1], method='SLSQP', constraints=c)); print('  ', r if isinstance(r, str) else (r.success, r.fun))
print('\n# K leastsq col_deriv, curve_fit with M == N and failures')
print('  ', leastsq(res, [1, 1, .5], Dfun=jac)[0], leastsq(res, [1, 1, .5], Dfun=lambda p: jac(p).T, col_deriv=True)[0])
print('  ', curve_fit(lambda x, a, b: a*x+b, [1, 2], [1, 3]), curve_fit(lambda x, a, b: a*x+b, [1, 2], [1, 3], method='trf')[1])
print('  ', t(lambda: curve_fit(lambda x, a, b: a*x+b, [1, 2, 3], [1, 3, 4], sigma=-np.eye(3))), '|', t(lambda: curve_fit(lambda x, a, b: a*np.exp(b*x), tt, y, maxfev=3)))
print('\n# L TNC scale and offset')
for k in (dict(), dict(scale=np.array([1., 10.])), dict(offset=np.array([5., -3.])), dict(scale=np.array([2., 2.]), offset=np.array([.1, .1]))):
    for b in (None, [(-2, 2), (-1, 3)]): r = minimize(rosen, [-1.2, 1], jac=rosen_der, method='TNC', bounds=b, options=dict(maxfun=1000, **k)); print('  ', k, b is not None, r.success, r.x)
print('   bounds=[None, (0, 2)]:', t(lambda: minimize(rosen, [-1.2, 1], method='TNC', bounds=[None, (0, 2)])))
print('\n# M old functions with full_output and retall')
for g, a in ((fmin, ()), (fmin_powell, ()), (fmin_cg, (rosen_der,)), (fmin_bfgs, (rosen_der,)), (fmin_ncg, (rosen_der,))):
    o = [t(lambda: g(rosen, [-1.2, 1], *a, disp=0, full_output=fo, retall=ra)) for fo in (0, 1) for ra in (0, 1)]
    print('  ', g.__name__, [len(q) if isinstance(q, tuple) else q if isinstance(q, str) else 'x' for q in o], 'allvecs', len(o[1][1]), 'distinct', len({tuple(v) for v in o[1][1]}), 'nit', o[2][2] if g is fmin else '')
print('\n# N BFGS and SR1 update with negative curvature matrix / reset')
for at in ('hess', 'inv_hess'):
    B = BFGS(init_scale=-np.eye(3)); B.initialize(3, at); B.update(np.array([1., 0, 0]), np.array([2., 0, 0])); print('  ', at, B.get_matrix().tolist())
print('\n# O Newton-CG: CG does not converge')
k = [0]
def bad(x, p): k[0] += 1; return p*(1+k[0]%7)*1e-3+np.roll(p, 1)*1e-3*np.sin(k[0])
r = t(lambda: minimize(rosen, [-1.2, 1, 1, 2, 3], jac=rosen_der, hessp=bad, method='Newton-CG')); print('  ', r if isinstance(r, str) else (r.status, r.message, r.jac))
