"""One HESSE at the exact minimum, starting with steps of 1e-6 to 1e8 standard deviations. Counts errors right within 1 %."""
import numpy as np, warnings, sys
from iminuit import Minuit
from iminuit._core import FunctionMinimum, MnHesse
warnings.simplefilter("ignore"); np.seterr(all="ignore")
c=lambda x:0
# functions of z (unit error), two correlated coordinates
F={"quadratic":(lambda a,b:a*a+b*b+1.2*a*b,np.array([[2,1.2],[1.2,2]])),
 "quartic":(lambda a,b:a*a+b*b+1.2*a*b+.1*a**4+.1*b**4,np.array([[2,1.2],[1.2,2]])),
 "poisson log":(lambda a,b:2*(25*(np.exp(a/5)-1-a/5)+100*(np.exp(b/10)-1-b/10)+25*(np.exp(a/5+b/10)-1-a/5-b/10)),None),
 "rosenbrock":(lambda a,b:100*((b+1)-(a+1)**2)**2+a*a,np.array([[802,-400],[-400,200]])),
 "cosh":(lambda a,b:2*(np.cosh(a+.9*b)-1)+b*b,np.array([[2,1.8],[1.8,1.62+2]])),
 "gauss nll":(lambda m,s:2*100*(np.log1p(s)+((1+m*m)/(1+s)**2-1)/2) if s>-1 else np.nan,np.array([[200,0],[0,400]]))}
H=F["poisson log"]; h=np.array([[2*25/25+2*25/25,2*25/50],[2*25/50,2*100/100+2*25/100]]); F["poisson log"]=(H[0],h)
steps=10.**np.arange(-6,9)
tot=0
for name,(f,h) in F.items():
  ex=np.sqrt(2*np.diag(np.linalg.inv(h)))
  for off in (0,1,1e3,1e6):
    row=""
    for s in steps:
        m=Minuit(lambda a,b:off+f(a,b),0,0); m.errordef=1
        fm=FunctionMinimum(m._last_state.trafo,np.zeros(2),np.diag((s*ex)**2),np.zeros(2),off,1.0,1e-4,0,10**6,False)
        MnHesse(m.strategy)(m._fcn,fm,0,1e-4)
        st=fm.state; e=np.array([st[0].error,st[1].error]); q=np.max(np.abs(e/ex-1)); ok=q<.01
        acc=fm.has_accurate_covar
        row+=" ok " if ok and acc else " bad" if acc else "  - "; tot+=ok and acc
    print(f"{name:12s}{off:8g}{row}")
print("right",tot,"of",len(F)*4*len(steps))
