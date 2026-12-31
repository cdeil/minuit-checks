import sys, timeit, numpy as np, mpmath as mp
from iminuit import Minuit, cost
from iminuit.cost import poisson_chi2, ExtendedBinnedNLL
mp.mp.dps = 60
rng = np.random.default_rng(1)
# 1. accuracy scan against mpmath
worst = {}
for logn in (0, 2, 4, 8, 12, 16):
    for logr in (-15,-12,-9,-6,-4,-3.2,-3.01,-2.99,-2,-1,0):
        errs=[]
        for _ in range(200):
            n = float(np.floor(10.0**logn*rng.uniform(1,10)))
            mu = n*(1+rng.choice([-1,1])*10.0**logr*rng.uniform(0.5,2))
            if mu<=0 or mu==n: continue
            ex = 2*(mp.mpf(n)*mp.log(mp.mpf(n)/mp.mpf(mu))+mp.mpf(mu)-mp.mpf(n))
            got = poisson_chi2(np.array([n]), np.array([mu]))
            errs.append(abs((mp.mpf(float(got))-ex)/ex))
        if errs: worst[(logn,logr)] = float(max(errs))
print("max relative error of poisson_chi2, rows log10 n, cols log10 |r|")
cols = (-15,-12,-9,-6,-4,-3.2,-3.01,-2.99,-2,-1,0)
print("      "+" ".join(f"{c:>8}" for c in cols))
for logn in (0,2,4,8,12,16):
    print(f"{logn:>5} "+" ".join(f"{worst.get((logn,c),float('nan')):8.1e}" for c in cols))
# 2. timing
for size in (20, 1000, 100000):
    n = rng.poisson(1000, size).astype(float); mu = n*(1+rng.normal(0,0.03,size))
    poisson_chi2(n, mu)
    t = min(timeit.repeat(lambda: poisson_chi2(n, mu), number=2000 if size<1e5 else 50, repeat=7))/(2000 if size<1e5 else 50)
    tn = min(timeit.repeat(lambda: cost._poisson_chi2_np(n, mu), number=2000 if size<1e5 else 50, repeat=7))/(2000 if size<1e5 else 50)
    n2 = n.reshape(-1, 4) if size%4==0 else n; mu2 = mu.reshape(n2.shape)
    try:
        t2 = min(timeit.repeat(lambda: poisson_chi2(n2, mu2), number=2000 if size<1e5 else 50, repeat=7))/(2000 if size<1e5 else 50)
    except Exception as exc:
        t2 = float('nan'); print('2-d input raises', type(exc).__name__)
    print(f"size {size:>6}: default {t*1e6:9.2f} us  numpy {tn*1e6:9.2f} us  2-d input {t2*1e6:9.2f} us")
# 3. where does the one-bin HESSE error go wrong
for e in (6, 8, 10, 11, 12, 13, 14, 15):
    n = 10**e; scale = np.sqrt(n)
    c = ExtendedBinnedNLL([n], [0, 1], lambda x, q: (n + scale*q)*x)
    m = Minuit(c, q=3.2).migrad().hesse()
    print(f"n=1e{e}: q={m.values['q']:+.4f} hesse error={m.errors['q']:.6g} valid={m.valid}")
