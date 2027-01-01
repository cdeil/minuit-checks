"""Properties that must hold: invariance, linear problems, consistent results."""
import numpy as np,scipy,warnings,collections
from scipy.optimize import least_squares,lsq_linear
warnings.simplefilter("ignore");np.seterr(all="ignore");print("scipy",scipy.__version__)
inf=np.inf;rng=np.random.default_rng(3)
def rec(fun,x0,**kw):
    tr=[]
    def f(x):tr.append(x.copy());return fun(x)
    r=least_squares(f,x0,**kw);return r,tr
T=dict(ftol=1e-12,xtol=1e-12,gtol=1e-12)
M=[("trf","exact"),("trf","lsmr"),("dogbox","exact"),("dogbox","lsmr"),("lm",None)]
def key(m,s,b):return f"{m:6s} {s or '':5s} {'bounds' if b else 'free'}"
# nonlinear family: y = sum of exp, power-of-two scalings give bit-exact transformations
t=np.linspace(0,3,20)
def prob(k):
    r=np.random.default_rng(k);p=r.uniform(.5,2,4);y=p[0]*np.exp(-p[1]*t)+p[2]*np.cos(p[3]*t)+.1*r.normal(size=20);x0=p*r.uniform(.6,1.5,4)
    F=lambda x:x[0]*np.exp(-x[1]*t)+x[2]*np.cos(x[3]*t)-y
    J=lambda x:np.array([np.exp(-x[1]*t),-x[0]*t*np.exp(-x[1]*t),np.cos(x[3]*t),-x[2]*t*np.sin(x[3]*t)]).T
    lo=p-np.array([.3,10,.0,10])*1.0;lo[2]=min(p[2]+.1,x0[2]-.05);hi=np.full(4,inf);hi[1]=max(p[1]*.9,x0[1]+.05) 
    return F,J,x0,lo-0,hi
def same(a,b,g=lambda z:z,tol=1e-9):
    return len(a)==len(b) and all(np.allclose(u,g(v),rtol=tol,atol=0) for u,v in zip(a,b))
res=collections.defaultdict(lambda:collections.Counter());bad=collections.defaultdict(list)
for m,s in M:
    for bnd in(0,1):
        if m=="lm" and bnd:continue
        K=key(m,s,bnd)
        for k in range(40):
            F,J,x0,lo,hi=prob(k);kw=dict(method=m,**T)
            if s:kw["tr_solver"]=s
            if bnd:
                x0=np.clip(x0,lo+.02,hi-.02);kw["bounds"]=(lo,hi)
            for xs in(None,"jac"):
                r,tr=rec(F,x0,jac=J,x_scale=xs,**kw)
                # permutation of residuals
                q=np.random.default_rng(k).permutation(20);r2,t2=rec(lambda x:F(x)[q],x0,jac=lambda x:J(x)[q],x_scale=xs,**kw);res[K,xs]["perm residuals"]+=same(tr,t2,tol=1e-6)
                # permutation of parameters
                q=np.array([2,0,3,1]);iq=np.argsort(q);k2=dict(kw)
                if bnd:k2["bounds"]=(lo[q],hi[q])
                r2,t2=rec(lambda x:F(x[iq]),x0[q],jac=lambda x:J(x[iq])[:,q],x_scale=xs,**k2);res[K,xs]["perm parameters"]+=same(tr,t2,lambda v:v[iq],1e-6)
                # residual scale
                for c in(2.**10,2.**-10):
                    k2=dict(kw);k2["gtol"]=max(kw["gtol"]*(c*c if m!="lm" else 1),3e-16);r2,t2=rec(lambda x:c*F(x),x0,jac=lambda x:c*J(x),x_scale=xs,**k2)
                    n=min(len(tr),len(t2));res[K,xs]["scale residuals %g"%c]+=same(tr[:n],t2[:n],tol=1e-6)
                # parameter scale
                d=np.array([2.**12,2.**-9,1,2.**5]);k2=dict(kw)
                if bnd:k2["bounds"]=(lo*d,hi*d)
                r2,t2=rec(lambda x:F(x/d),x0*d,jac=lambda x:J(x/d)/d,x_scale=xs if xs else d,**k2)
                n=min(len(tr),len(t2));res[K,xs]["scale parameters"]+=same(tr[:n],t2[:n],lambda v:v/d,1e-6)
print("== paths equal, of 40");cols=sorted({c for v in res.values() for c in v})
print(" "*22+"x_scale ",*cols,sep=" | ")
for (K,xs),v in res.items():print(f"{K:22s}",f"{str(xs):5s}",*[f"{v[c]:>{len(c)}}" for c in cols],sep=" | ")
print("== linear problem: calls until the solution, start far away")
for m,s in M:
    cnt=[];err=[]
    for k in range(20):
        r=np.random.default_rng(k);A=r.normal(size=(12,4));b=r.normal(size=12);x0=100*r.normal(size=4);sol=np.linalg.lstsq(A,b,rcond=None)[0]
        kw=dict(method=m,jac=lambda x:A,**T)
        if s:kw["tr_solver"]=s
        R,tr=rec(lambda x:A@x-b,x0,**kw);e=[np.linalg.norm(v-sol)/np.linalg.norm(sol) for v in tr];cnt.append(next((i for i,v in enumerate(e) if v<1e-10),-1));err.append(e[-1])
    print(m,s,"step that reaches it",collections.Counter(cnt),"final error",f"{max(err):.1g}")
print("== consistency of the result and monotone cost")
for m,s in M:
    for bnd in(0,1):
        if m=="lm" and bnd:continue
        for loss in("linear","soft_l1","huber","cauchy") if m!="lm" else("linear",):
            for stop in("normal","callback","max_nfev"):
                if m=="lm" and stop=="callback":continue
                c=collections.Counter();N=0
                for k in range(40):
                    F,J,x0,lo,hi=prob(k);kw=dict(method=m,loss=loss,f_scale=.3)
                    if s:kw["tr_solver"]=s
                    if bnd:x0=np.clip(x0,lo+.02,hi-.02);kw["bounds"]=(lo,hi)
                    costs=[]
                    def cb(intermediate_result):
                        costs.append(intermediate_result.cost)
                        if stop=="callback" and len(costs)==3:raise StopIteration
                    if m!="lm":kw["callback"]=cb
                    if stop=="max_nfev":kw["max_nfev"]=4
                    r=least_squares(F,x0,jac=J,**kw);f=F(r.x);z=(f/.3)**2;N+=1
                    rho={"linear":f*f,"soft_l1":.09*2*((1+z)**.5-1),"huber":.09*np.where(z<=1,z,2*z**.5-1),"cauchy":.09*np.log1p(z)}[loss]
                    d1={"linear":1+0*z,"soft_l1":(1+z)**-.5,"huber":np.where(z<=1,1,np.maximum(z,1)**-.5),"cauchy":1/(1+z)}[loss]
                    g=J(r.x).T@(d1*f)
                    c["fun"]+=not np.allclose(r.fun,f,atol=1e-12);c["cost"]+=not np.isclose(r.cost,rho.sum()/2);c["grad"]+=not np.allclose(r.grad,g,atol=1e-8*(1+abs(g).max()))
                    if loss=="linear":c["jac"]+=not np.allclose(r.jac,J(r.x))
                    if m=="trf":
                        v=np.ones(4)
                        if bnd:v=np.where((g<0)&np.isfinite(hi),hi-r.x,np.where((g>0)&np.isfinite(lo),r.x-lo,1))
                        o=abs(g*v).max()
                    elif m=="dogbox":
                        act=((r.x==lo)&(g>0))|((r.x==hi)&(g<0)) if bnd else np.zeros(4,bool);o=abs(np.where(act,0,g)).max()
                    else:o=abs(g).max()
                    c["optimality"]+=not np.isclose(r.optimality,o,rtol=1e-3,atol=1e-9)
                    if bnd:
                        want=np.where(np.isfinite(lo)&(r.x-lo<=1e-8*np.maximum(1,abs(lo))),-1,np.where(np.isfinite(hi)&(hi-r.x<=1e-8*np.maximum(1,abs(hi))),1,0));c["active_mask"]+=not np.array_equal(want,r.active_mask);c["outside"]+=not np.all((r.x>=lo)&(r.x<=hi))
                    c["cost increases"]+=any(b>a*(1+1e-13) for a,b in zip(costs,costs[1:]))
                v={a:b for a,b in c.items() if b}
                if v:print(key(m,s,bnd),loss,stop,"of",N,v)
