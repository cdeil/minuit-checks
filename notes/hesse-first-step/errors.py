import numpy as np, warnings
from iminuit import Minuit
from problems import P
warnings.simplefilter("ignore"); np.seterr(all="ignore")
M={"Nelder-Mead":0,"BFGS":1,"L-BFGS-B":1,"TNC":1,"SLSQP":1,"trust-constr":1,"COBYQA":0,"migrad":0}
print("largest relative deviation of an error from the exact Hessian: after the fit | after one more hesse()")
print(f"{'':12s}"+"".join(f"{p:>20s}" for p in P))
for me,g in M.items():
    row=f"{me:12s}"
    for name,pr in P.items():
        m=Minuit(pr["f"],pr["x0"],grad=pr["g"] if g else None);m.errordef=pr["up"]
        if pr["limits"]: m.limits=pr["limits"]
        m.migrad() if me=="migrad" else m.scipy(method=me)
        if not m.valid: row+=f"{'invalid':>20s}"; continue
        ex=np.sqrt(2*pr["up"]*np.diag(np.linalg.inv(pr["h"](np.array(m.values)))))
        e=lambda: np.max(np.abs(np.sqrt(np.diag(m.covariance))/ex-1))
        a=e();m.hesse();row+=f"{a:10.4f}|{e():<9.4f}"
    print(row)
