# parameters far from zero with error 1 (a mass of 1e6 +- 1), and what the gradient option does
import numpy as np, warnings; warnings.simplefilter("ignore")
from scipy.optimize import minimize
from iminuit import Minuit
Ci=np.linalg.inv([[1,.5],[.5,1]])
print("distance to the minimum in sigma / calls / ok; x = X +- 1, f = chi2/2 + 100")
print(f"{'':22s}"+"".join(f"{'X=%g'%X:>20s}" for X in (1,1e2,1e4,1e6,1e8)))
for m in("BFGS","L-BFGS-B","SLSQP","TNC","trust-constr"):
  for j in(None,"2-point","3-point"):
    row=f"{m+' '+str(j):22s}"
    for X in (1,1e2,1e4,1e6,1e8):
      c=[0]
      def f(x): c[0]+=1; d=x-X; return float(.5*d@Ci@d+.05*np.sum(d**4)+100)
      r=minimize(f,np.array([X+2.,X-3]),method=m,jac=j); d=r.x-X; row+=f"{('ok ' if r.success else 'FAIL ')+'%.0e '%np.sqrt(d@Ci@d)+str(c[0]):>20s}"
    print(row)
row=f"{'migrad':22s}"
for X in (1,1e2,1e4,1e6,1e8):
    def f(x): d=x-X; return float(.5*d@Ci@d+.05*np.sum(d**4)+100)
    m=Minuit(f,[X+2.,X-3]); m.errordef=.5; m.migrad(); d=np.array(m.values)-X; row+=f"{('ok ' if m.valid else 'FAIL ')+'%.0e '%np.sqrt(d@Ci@d)+str(m.nfcn):>20s}"
print(row)
print("\nMIGRAD, function multiplied, errordef scaled with it")
for mu in (1e-10,1e-5,1,1e5,1e10):
    m=Minuit(lambda x:mu*float(.5*(x-1)@Ci@(x-1)+.05*np.sum((x-1)**4)),[3.,-2.]); m.errordef=.5*mu; m.migrad(); d=np.array(m.values)-1; print(mu,m.valid,f"{np.sqrt(d@Ci@d):.0e}",m.nfcn)
