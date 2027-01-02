"""Muller in root_scalar: success, calls and false convergence, compared with secant."""
import warnings, math, numpy as np
from scipy.optimize import root_scalar
warnings.simplefilter('ignore'); np.seterr(all='ignore')
rng=np.random.default_rng(3)
F={'cubic':lambda z:z**3-2*z-5,'exp':lambda z:np.exp(z)-5,'cos':lambda z:np.cos(z)-z,'z^5 (multiple)':lambda z:z**5,'(z-1)^2':lambda z:(z-1)**2,'1/z (no root)':lambda z:1/z,'exp (no root)':lambda z:np.exp(z),'atan':lambda z:np.arctan(z),'z*exp(-z)':lambda z:z*np.exp(-z),'sign(re)':lambda z:np.sign(z.real)+.5,'log':lambda z:np.log(z)}
for n,f in F.items():
    out=[]
    for m in('muller','secant'):
        ok=bad=calls=im=0
        for i in range(200):
            x=rng.uniform(.3,3)+np.array([0,.3,.7])
            try: r=root_scalar(f,x0=x[0],x1=x[1],method=m,**({'x2':x[2]} if m=='muller' else {}))
            except Exception as e: continue
            res=abs(f(np.complex128(r.root))) if m=='muller' else abs(f(r.root))
            g=res<1e-6; ok+=r.converged and g; bad+=r.converged and not g; calls+=r.function_calls; im+=abs(np.imag(r.root))>1e-6
        out.append(f'{m}: ok {ok} converged-but-|f|>1e-6 {bad} complex {im} calls {calls/200:.1f}')
    print(f'{n:16s}','  '.join(out))
for n,a in {'math.cos':dict(f=lambda z:math.cos(z)-z),'args':dict(f=lambda z,a:z**2-a,args=(2,)),'x2 and bracket':dict(f=lambda z:z**2-2,bracket=[0,2])}.items():
    f=a.pop('f')
    try: r=root_scalar(f,x0=1,x1=1.5,x2=2,**a); print(n,r.method,r.root,type(r.root).__name__)
    except Exception as e: print(n,type(e).__name__,e)
try: print('x2 with secant:',root_scalar(lambda z:z**2-2,x0=1,x1=1.5,x2=2,method='secant').root)
except Exception as e: print(e)
