"""NIST StRD: parameters and standard errors. Argument: the folder fit-cases of this repository."""
import json,sys,warnings,os
import numpy as np, scipy, lmfit
sys.path.insert(0,sys.argv[1]); import nist
from scipy.optimize import curve_fit,least_squares
from iminuit import Minuit
import iminuit
print(scipy.__version__,iminuit.__version__,lmfit.__version__)
warnings.simplefilter("ignore"); np.seterr(all="ignore")
_l=np.logaddexp
np.logaddexp=lambda a,b: np.log1p(np.exp(b)) if np.iscomplexobj(b) and a==0 else _l(a,b)
E=json.loads(nist.FIXTURE.read_text())
def dig(v,t): 
    d=np.abs(np.asarray(v,float)-t)/np.abs(t); return float(np.min(np.clip(-np.log10(np.maximum(d,1e-16)),0,11))) if np.all(np.isfinite(d)) else 0.
def jac(f,p):
    p=np.asarray(p,float); J=[]
    for i in range(len(p)):
        h=1e-30*max(abs(p[i]),1e-30); q=p.astype(complex); q[i]+=1j*h; J.append(f(q).imag/h)
    return np.array(J).T
def via_cf(**k):
    def run(r,y0,J,start,dof):
        k2=dict(k)
        if k2.pop("J",0): k2["jac"]=lambda x,*p:J(p)
        p,c,i,m,ier=curve_fit(lambda x,*p:r(np.array(p)),np.zeros(len(y0)),np.zeros(len(y0)),p0=start,full_output=True,**k2)
        return True,p,np.sqrt(np.diag(c))
    return run
def via_ls(**k):
    def run(r,y0,J,start,dof):
        R=least_squares(r,start,**k); c=np.linalg.pinv(R.jac.T@R.jac)*2*R.cost/dof
        return R.success,R.x,np.sqrt(np.diag(c))
    return run
def lm(r,y0,J,start,dof):
    P=lmfit.Parameters(); [P.add(f"p{i}",v) for i,v in enumerate(start)]
    R=lmfit.minimize(lambda q:r(np.array([v.value for v in q.values()])),P); v=list(R.params.values())
    return R.success,[a.value for a in v],[np.nan if a.stderr is None else a.stderr for a in v]
def mig(grad,tol=.1,jc=False):
    def run(r,y0,J,start,dof):
        fc=lambda p:float((r(p)**2).sum())
        g=(lambda p:2*J(p).T@r(np.asarray(p))) if grad else None
        m=Minuit(fc,np.array(start,float),grad=g); m.tol=tol; m.migrad(); m.hesse()
        p=np.array(m.values)
        if jc: 
            A=J(p); s=np.linalg.norm(A,axis=0); e=np.sqrt(np.diag(np.linalg.pinv((A/s).T@(A/s))))/s
        else: e=np.array(m.errors)
        return m.valid,p,e
    return run
M={"curve_fit lm":via_cf(method="lm"),"curve_fit lm + jac":via_cf(method="lm",J=1),"curve_fit trf":via_cf(method="trf"),"trf diff_step=1.5e-8":via_cf(method="trf",diff_step=1.5e-8),"trf 3-point":via_cf(method="trf",jac="3-point"),"curve_fit trf + jac":via_cf(method="trf",J=1),"trf x_scale=jac":via_cf(method="trf",x_scale="jac"),"trf x_scale=jac + jac":via_cf(method="trf",x_scale="jac",J=1),"curve_fit dogbox":via_cf(method="dogbox"),"dogbox x_scale=jac":via_cf(method="dogbox",x_scale="jac"),"least_squares lm":via_ls(method="lm"),"lmfit leastsq":lm,"migrad hesse":mig(0),"migrad hesse + grad":mig(1),"migrad + grad, J cov":mig(1,jc=True),"migrad tol 1e-4 + grad, J cov":mig(1,1e-4,True)}
for scaled in (1,0):
  print("residuals scaled to chi2=dof" if scaled else "raw residuals (sigma=1)")
  for name,run in M.items():
    if not scaled and "migrad" in name: continue
    good=wrong=fail=0;dp=[];ds=[];calls=[];bad=[];sdbad=0
    for prob,e in E.items():
      raw=nist.residual(prob,e);dof=len(e["rows"])-len(e["solution"]);s=np.sqrt(dof/e["rss"]) if scaled else 1.
      for k,start in enumerate(e["starts"]):
        cnt=[0]
        def r(p,cnt=cnt):
            cnt[0]+=1; return s*raw(p)
        J=lambda p:jac(lambda q:s*raw(q),p)
        try: ok,p,err=run(r,e["rows"],J,start,dof)
        except Exception as ex: fail+=1;bad.append(f"{prob}{k+1}:{'limit' if 'maximum' in str(ex) or 'maxfev' in str(ex) else type(ex).__name__}");continue
        v=s*raw(np.array(p,float));right=abs(v@v/s**2/e["rss"]-1)<1e-4*(1 if 1 else 1)*100/dof or (v@v/s**2<1e-15 and e["rss"]<1e-15)
        if not ok: fail+=1;bad.append(f"{prob}{k+1}:notok{'(right)' if right else ''}");continue
        if not right: wrong+=1;bad.append(f"{prob}{k+1}:WRONG rss ratio {v@v/s**2/e['rss']:.3g}");continue
        good+=1;calls.append(cnt[0]);dp.append(dig(p,np.array(e["solution"])));ds.append(dig(err,np.array(e["sd"])))
        if ds[-1]<1: bad.append(f"{prob}{k+1}:sd {ds[-1]:.1f}")
    print(f"{name:30s} right {good} wrong {wrong} fail {fail} calls {np.median(calls):.0f} digits p med {np.median(dp):.1f} min {min(dp):.1f} sd med {np.median(ds):.1f} min {min(ds):.1f} sd within 1% {sum(np.array(ds)>=2)} {bad}")
