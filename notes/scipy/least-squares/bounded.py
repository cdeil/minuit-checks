"""Random bounded problems: does a reported success belong to a minimum? Argument: problems per row."""
import numpy as np,scipy,warnings,collections,sys
from scipy.optimize import least_squares,lsq_linear
warnings.simplefilter("ignore");np.seterr(all="ignore");print("scipy",scipy.__version__)
inf=np.inf
N=int(sys.argv[1])
def kkt(J,f,x,lo,hi):
    # largest relative reduction of the cost by one bounded linear step: 0 at a minimum
    r=lsq_linear(J,-f,bounds=(np.minimum(lo-x,0),np.maximum(hi-x,1e-300)),method="bvls",tol=1e-14);return 1-2*r.cost/(f@f)
for kind in("linear","nonlinear"):
  for m,s in(("trf","exact"),("trf","lsmr"),("dogbox","exact"),("dogbox","lsmr")):
    for xs in(1.,"jac"):
      for where in("inside","on bound"):
        st=collections.Counter();bad=0;calls=[];worst=(0,);ex=[]
        for k in range(N):
            r=np.random.default_rng(k);n=r.integers(2,7);mm=n+r.integers(2,20);A=r.normal(size=(mm,n))@np.diag(10**r.uniform(-1.5,1.5,n));sol=r.normal(size=n)*3;b=A@sol+r.normal(size=mm)*.5
            lo=sol-np.where(r.random(n)<.5,r.exponential(size=n)*2-1,10);hi=lo+r.exponential(size=n)*4+.1;lo[r.random(n)<.2]=-inf;hi[r.random(n)<.2]=inf
            a_,b_=np.where(np.isfinite(lo),lo,np.where(np.isfinite(hi),hi-5,-5)),np.where(np.isfinite(hi),hi,np.where(np.isfinite(lo),lo+5,5))
            x0=a_+(b_-a_)*r.uniform(.05,.95,n)
            if where=="on bound":q=r.random(n);x0=np.where((q<.4)&np.isfinite(lo),lo,np.where((q>.6)&np.isfinite(hi),hi,x0))
            if kind=="linear":F=lambda x:A@x-b;J=lambda x:A
            else:F=lambda x:np.tanh((A@x-b)/30)*30+.05*(A@x-b);J=lambda x:((1/np.cosh((A@x-b)/30)**2)+.05)[:,None]*A
            try:R=least_squares(F,x0,jac=J,bounds=(lo,hi),method=m,tr_solver=s,x_scale=xs)
            except Exception as e:st[type(e).__name__]+=1;continue
            st[R.status]+=1;calls.append(R.nfev)
            if R.success:
                gap=kkt(J(R.x),F(R.x),R.x,lo,hi)
                if gap>1e-4:bad+=1;ex.append((round(gap,4),k,R.status,R.nfev))
        ex.sort(reverse=True);print(f"{kind:9s} {m:6s} {s:5s} {xs!s:4s} {where:8s} success but not a minimum {bad:4d}/{N} status {dict(sorted(st.items(),key=str))} calls {np.median(calls):.0f} worst {ex[:3]}")
