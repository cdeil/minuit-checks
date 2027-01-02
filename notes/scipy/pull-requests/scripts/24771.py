"""Jacobian calls: reported njev against the real count (root, leastsq, fsolve, curve_fit)."""
import numpy as np
from scipy import optimize as o
f=lambda x:np.array([x[0]**2+x[1]-3, x[0]-x[1]**2+1.]); J=lambda x:np.array([[2*x[0],1],[1,-2*x[1]]])
class C:
    def __init__(s,f): s.f=f; s.n=0
    def __call__(s,*a): s.n+=1; return s.f(*a)
for m in ('hybr','lm'):
    F,G=C(f),C(J); r=o.root(F,[1.,1.5],jac=G,method=m); print(m,'nfev',r.nfev,F.n,'njev',r.njev,G.n)
    F=C(lambda x:(f(x),J(x))); r=o.root(F,[1.,1.5],jac=True,method=m); print(m,'jac=True nfev',r.nfev,'njev',r.get('njev'),'real calls of fun',F.n)
    F=C(f); r=o.root(F,[1.,1.5],method=m); print(m,'no jac nfev',r.nfev,F.n,'njev' in r)
F,G=C(f),C(J); x,i,*_=o.fsolve(F,[1.,1.5],fprime=G,full_output=True); print('fsolve',i['nfev'],F.n,i['njev'],G.n)
F,G=C(f),C(J); x,_,i,*_=o.leastsq(F,[1.,1.5],Dfun=G,full_output=True); print('leastsq',i['nfev'],F.n,i['njev'],G.n)
F,G=C(f),C(lambda x:J(x).T); x,_,i,*_=o.leastsq(F,[1.,1.5],Dfun=G,col_deriv=True,full_output=True); print('leastsq col_deriv',i['nfev'],F.n,i['njev'],G.n)
t=np.linspace(0,1,9); G=C(lambda t,a,b:np.c_[np.exp(b*t),a*t*np.exp(b*t)]); M=C(lambda t,a,b:a*np.exp(b*t))
i=o.curve_fit(M,t,2*np.exp(.5*t)+.01*np.cos(9*t),p0=[1.,0.],jac=G,full_output=True)[2]; print('curve_fit',i['nfev'],M.n,i.get('njev'),G.n)
