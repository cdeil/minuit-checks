"""root_scalar(method='newton') without fprime: calls of f, and awkward inputs."""
import warnings, numpy as np
from scipy.optimize import root_scalar
warnings.simplefilter('ignore')
def run(name, f, x0, **k):
    c=[0]
    def g(x,*a): c[0]+=1; return f(x,*a)
    try:
        r=root_scalar(g,x0=x0,method='newton',**k)
        print(f'{name:28s} root={r.root!r} it={r.iterations} reported={r.function_calls} real={c[0]} {r.converged}')
    except Exception as e: print(f'{name:28s} {type(e).__name__}: {str(e)[:90]}')
run('cube', lambda x:x**3-2*x-5, 2.)
run('cos', lambda x:np.cos(x)-x, 1.)
run('exp', lambda x:np.exp(x)-5, 3.)
run('int x0', lambda x:x**3-2*x-5, 2)
run('args', lambda x,a:x**2-a, 1., args=(3.,))
run('complex', lambda z:z**3-1, 1+1j)
run('complex2', lambda z:z**2+1, .5+.5j)
run('size-1 array x0', lambda x:x**2-2, np.array([1.]))
run('size-2 array x0', lambda x:x**2-2, np.array([1.,2.]))
run('f returns (1,)', lambda x:np.array([x**2-2]), 1.)
run('f returns (1,1)', lambda x:np.array([[x**2-2]]), 1.)
run('nan', lambda x:np.nan*x, 1.)
run('x0 nan', lambda x:x**2-2, np.nan)
run('float32', lambda x:np.float32(x**2-2), np.float32(1))
run('int f', lambda x:int(x>2)-0, 1)
run('no conv', lambda x:x**2+1, .7, maxiter=5)
run('root at start', lambda x:x-1, 1.)
