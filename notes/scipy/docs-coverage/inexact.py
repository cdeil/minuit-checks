import warnings; warnings.simplefilter('ignore')
import numpy as np
from scipy.optimize import *
from scipy.optimize import rosen, rosen_der, rosen_hess, rosen_hess_prod
for n in (5, 30, 100):
    for ie in (True, False):
        t=[0,0,0]
        for i in range(30):
            r=minimize(rosen,np.random.default_rng(i).uniform(-2,2,n),jac=rosen_der,hessp=rosen_hess_prod,method='trust-krylov',options=dict(inexact=ie,maxiter=5000)); t[0]+=r.nit; t[1]+=r.nhev; t[2]+=r.success
        print('n',n,'inexact',ie,'iterations',t[0],'products',t[1],'success',t[2])
x=minimize(rosen,[1.3,.7,.8,1.9,1.2],jac=rosen_der,hessp=rosen_hess_prod,method='trust-krylov',options=dict(gtol=1e-8)); print('tutorial',x.nit,x.nfev,x.njev,x.nhev)
x=minimize(rosen,[1.3,.7,.8,1.9,1.2],jac=rosen_der,hessp=rosen_hess_prod,method='trust-ncg',options=dict(gtol=1e-8)); print('tutorial',x.nit,x.nfev,x.njev,x.nhev)
def t(f):
    try: return f()
    except Exception as e: return type(e).__name__, str(e)[:80]
print(t(lambda: curve_fit(lambda x,a,b:a*x+b,[1.,2,3],[1.,2,4],p0=[1,1],bounds=Bounds(0,10))), t(lambda: curve_fit(lambda x,a,b:a*x+b,[1.,2,3],[1.,2,4],bounds=Bounds([0,0],[10,10]))[0]))
