"""Errors after Nelder-Mead, and after MIGRAD and a second HESSE, with relative noise and a constant: share within 2 %, and off by more than 10 % but called accurate."""
import numpy as np, warnings, struct, zlib
from iminuit import Minuit
warnings.simplefilter("ignore"); np.seterr(all="ignore")
def noisy(f,eps):
    def g(a,b):
        v=f(a,b)
        if eps: v*=1+eps*(zlib.crc32(struct.pack("dd",a,b))/2**31-1)
        return v
    return g
rng=np.random.default_rng(3)
print(f"{'method':12s}{'noise':>8s}{'constant':>9s}{'valid':>7s}{'within 2%':>10s}{'bad, accurate':>14s}{'calls':>7s}")
for me in ("Nelder-Mead","migrad"):
  for off in (1,10,1e2,1e4,1e5):
    for eps in (0,1e-10,1e-8,1e-7):
        rng=np.random.default_rng(3); N=200; v=g=b=c=0
        for k in range(N):
            s=10**rng.uniform(-3,3,2); r=rng.uniform(-.95,.95); q=rng.uniform(0,.3); x0=rng.normal(0,2,2); kk=rng.uniform(0,.3)
            f=lambda a,b: off+((a/s[0])**2+(b/s[1])**2-2*r*a*b/s[0]/s[1])/(1-r*r)+q*(a/s[0])**4+kk*(a/s[0])**2*(b/s[1])
            m=Minuit(noisy(f,eps),*(x0*s*.3)); m.errordef=1; m.errors=s*.3
            (m.migrad().hesse() if me=="migrad" else m.scipy(method=me)); ex=s; e=np.array(m.errors)
            z=np.array(m.values)/s
            h=lambda d:0
            # exact errors at the minimum zero
            d=np.max(np.abs(e/ex-1)); at=np.max(np.abs(z))<.02
            v+=m.valid; g+=m.valid and d<.02; b+=m.valid and m.accurate and d>.1 and at; c+=m.nfcn
        print(f"{me:12s}{eps:8.0e}{off:9g}{v:7d}{g:10d}{b:14d}{c/N:7.0f}")
