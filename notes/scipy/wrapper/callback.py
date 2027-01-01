import numpy as np, scipy, scipy.optimize as so, warnings, inspect
from problems import P
warnings.simplefilter("ignore")
print(scipy.__version__); pr=P["peak5"]
ME=["Nelder-Mead","Powell","CG","BFGS","Newton-CG","L-BFGS-B","TNC","COBYLA","COBYQA","SLSQP","trust-constr","dogleg","trust-ncg","trust-exact","trust-krylov"]
for me in ME:
    g=me not in("Nelder-Mead","Powell","COBYLA","COBYQA"); pr=P["exp3"]
    kw=dict(jac=pr["g"]) if g else {}
    if me in("dogleg","trust-ncg","trust-exact","trust-krylov"): kw["hess"]=pr["h"]
    out=[]
    for style in ("x","ir"):
        seen={};rows=[]
        def f(p): v=pr["f"](p); seen[np.asarray(p).tobytes()]=v; return v
        if style=="x":
            def cb(xk,*a): rows.append((xk.copy(),None))
        else:
            def cb(intermediate_result): r=intermediate_result; rows.append((r.x.copy(),r.get("fun")))
        try:
            r=so.minimize(f,pr["x0"],method=me,callback=cb,**kw)
            known=sum(np.asarray(x).tobytes() in seen for x,_ in rows); fun=sum(v is not None for _,v in rows)
            last=bool(rows) and np.array_equal(rows[-1][0],r.x)
            out.append(f"{style}: {len(rows)} rows, nit {r.get('nit')}, x evaluated before {known}, fun given {fun}, last row is result {last}")
        except Exception as e: out.append(f"{style}: {type(e).__name__} {str(e)[:60]}")
    print(f"{me:13s}"," | ".join(out))
