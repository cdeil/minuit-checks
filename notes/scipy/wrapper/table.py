import json,sys
import numpy as np
def sel(R,s): return [r for r in R if r["method"]!="migrad" and r["stra"]==s and "exc" not in r and not(r["problem"]=="nll3" and not r["lim"])]
B={"Nelder-Mead","Powell","L-BFGS-B","TNC","COBYLA","COBYQA","SLSQP","trust-constr"}
def sel2(R,s): return [r for r in sel(R,s) if not(r["lim"] and r["method"] not in B)]
def q(v): return f"{100*v:.2g} %" if np.isfinite(v) else "-"
for f in sys.argv[1:]:
  R=json.load(open(f)); print("\n##",f)
  for s in (0,1):
    print(f"\nstrategy {s}\n\n| Method | Fits | SciPy success | iminuit valid | success, not valid | not success, valid | valid but > 0.01 up off | limit flag | error off: median | largest |\n|---|"+"---:|"*9)
    for me in dict.fromkeys(r["method"] for r in R if r["method"]!="migrad"):
      r=[x for x in sel2(R,s) if x["method"]==me]; e=[x["errmax"] for x in r if x["valid"] and not x["second"]] or [np.nan]
      print(f"| {me} | {len(r)} | {sum(x['success'] for x in r)} | {sum(x['valid'] for x in r)} | {sum(x['success'] and not x['valid'] for x in r)} | {sum(x['valid'] and not x['success'] for x in r)} | {sum(x['valid'] and not x['dist']<.01 for x in r)} | {sum(x['limit'] for x in r)} | {q(np.median(e))} | {q(max(e))} |")
    a=sel2(R,s); print("total",len(a),"succ&!valid",sum(x['success'] and not x['valid'] for x in a),"of these >0.01 off",sum(x['success'] and not x['valid'] and not x['dist']<.01 for x in a),"valid&!succ",sum(x['valid'] and not x['success'] for x in a),"of these >.01 off",sum(x['valid'] and not x['success'] and not x['dist']<.01 for x in a),"valid&>.01",sum(x['valid'] and not x['dist']<.01 for x in a),"success&>.01",sum(x['success'] and not x['dist']<.01 for x in a))
