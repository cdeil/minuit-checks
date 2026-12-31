import importlib.util, sys, timeit, numpy as np
import iminuit  # from PYTHONPATH (any tree; only _core is needed)
def load(name, path):
    spec = importlib.util.spec_from_file_location("iminuit."+name, path); m = importlib.util.module_from_spec(spec); sys.modules["iminuit."+name]=m; spec.loader.exec_module(m); return m
T=sys.argv[1]
mods = {k: load("cost_"+k.replace("-","_"), f"{T}/{d}/src/iminuit/cost.py") for k,d in [("develop","before-poisson-deviance-fit"),("codex","poisson-deviance-fit"),("new","poisson-wip")]}
rng=np.random.default_rng(1)
for size in (20,100,1000,100000):
    n = rng.poisson(1000,size).astype(float); mu=n*(1+rng.normal(0,0.03,size)); gmu = rng.normal(size=(3,size))
    num = 3000 if size<1e5 else 60
    res={}
    for rep in range(9):
        for k,m in mods.items():
            for label,fn in (("np",lambda m=m: m._poisson_chi2_np(n,mu)),("nb",lambda m=m: m.poisson_chi2(n,mu)),("grad",lambda m=m: m._poisson_chi2_grad(n,mu,gmu))):
                t=timeit.timeit(fn,number=num)/num*1e6
                res[(k,label)]=min(res.get((k,label),1e9),t)
    print(f"size {size:>6} | "+" | ".join(f"{label}: "+" ".join(f"{k} {res[(k,label)]:8.2f}" for k in mods) for label in ("np","nb","grad")))
