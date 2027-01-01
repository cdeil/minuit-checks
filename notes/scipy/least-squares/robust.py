"""Are the errors of fits with a robust loss right? Straight line, 60 points, 2000 toys."""
import warnings
import numpy as np, scipy, lmfit
from scipy.optimize import curve_fit, least_squares
from iminuit import Minuit
from iminuit.cost import LeastSquares
warnings.simplefilter("ignore")
print("scipy",scipy.__version__)
f=lambda x,a,b:a+b*x
x=np.linspace(-1,1,60);N=2000
psi={"soft_l1":lambda r:(r/np.sqrt(1+r*r),(1+r*r)**-1.5),"huber":lambda r:(np.clip(r,-1,1),(abs(r)<1)*1.),"cauchy":lambda r:(r/(1+r*r),(1-r*r)/(1+r*r)**2),"linear":lambda r:(r,np.ones_like(r))}
X=np.array([np.ones(60),x]).T
for outl in (0,.1):
  for loss in ("linear","soft_l1","huber","cauchy"):
    rng=np.random.default_rng(5);R={k:[] for k in("curve_fit","absolute","sandwich","lmfit","iminuit")};B=[]
    for t in range(N):
      e=rng.normal(size=60);e[rng.random(60)<outl]*=10;y=1+2*x+e
      p,c=curve_fit(f,x,y,p0=[1,2],method="trf",loss=loss);B.append(p[1]);R["curve_fit"].append(c[1,1]**.5)
      R["absolute"].append(curve_fit(f,x,y,p0=[1,2],method="trf",loss=loss,sigma=np.ones(60),absolute_sigma=True)[1][1,1]**.5)
      a,b=psi[loss](y-f(x,*p));H=np.linalg.inv((X.T*b)@X);R["sandwich"].append((H@(X.T*a**2)@X@H)[1,1]**.5*(60/58)**.5)
      if t<400:
        P=lmfit.Parameters();P.add("a",1);P.add("b",2);r=lmfit.minimize(lambda q:f(x,q["a"].value,q["b"].value)-y,P,method="least_squares",loss=loss);R["lmfit"].append(r.params["b"].stderr)
        if loss in("linear","soft_l1"):
          m=Minuit(LeastSquares(x,y,1.,f,loss=loss),1,2).migrad();m.hesse();R["iminuit"].append(m.errors[1])
    B=np.array(B);true=B.std()
    print(f"outliers {outl} {loss:8s} true spread {true:.3f} | reported/true, coverage:",*[f"{k} {np.median(v)/true:.2f} {np.mean(abs(B[:len(v)]-2)<np.array(v)):.2f}" for k,v in R.items() if v],sep="  ")
