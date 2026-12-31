"""Compare variants. Usage: compare.py DIRECTORY base VARIANT...

DIRECTORY holds dim-VARIANT.jsonl from fit-cases/dimensions/run.py and old-VARIANT.jsonl from workflow.py.
"""

import json, sys
from statistics import median

T = sys.argv[1]


def rd(p, k):
    return {tuple(r[x] for x in k): r for r in map(json.loads, open(p))}


vs = sys.argv[2:]
D = {v: rd(f"{T}/dim-{v}.jsonl", ("case", "method")) for v in vs}
O = {v: rd(f"{T}/old-{v}.jsonl", ("group", "case", "variant")) for v in vs}


def eg(r, t=0.1):
    return "err_min" in r and r["err_min"] > 1 - t and r["err_max"] < 1 + t


print(
    "DIM: ok=valid&correct; accW=accurate&valid but point wrong; accE=accurate, correct, but errors off >10%; accG=accurate and right errors; notaccG= right errors, not accurate"
)
for m in (
    "default then-again strategy-0 gradient then-hesse strategy-2 simplex-first".split()
):
    for v in vs:
        R = [r for (c, mm), r in D[v].items() if mm == m and r["kind"] != "none"]
        B = {
            c: r for (c, mm), r in D["base"].items() if mm == m and r["kind"] != "none"
        }
        ok = [r for r in R if r["valid"] and r["correct"]]
        okb = lambda r: r["valid"] and r["correct"]
        lost = [r["case"] for r in R if okb(B[r["case"]]) and not okb(r)]
        gain = [r["case"] for r in R if not okb(B[r["case"]]) and okb(r)]
        reg = [r for r in R if r["kind"] == "regular"]
        a = [r for r in reg if r["valid"] and r["accurate"]]
        ratio = [
            (r["nfcn"] + r["ngrad"]) / (B[r["case"]]["nfcn"] + B[r["case"]]["ngrad"])
            for r in ok
            if okb(B[r["case"]])
        ]
        print(
            f"{m:11} {v:14} ok={len(ok)} gain={gain} lost={lost} accW={sum(not r['correct'] for r in a)} accE={sum(r['correct'] and not eg(r) for r in a)} accG={sum(eg(r) and r['correct'] for r in a)} notaccG={sum(r['valid'] and r['correct'] and eg(r) and not r['accurate'] for r in reg)} errgood={sum(eg(r) for r in reg if r['valid'])} calls x{sum(ratio) / len(ratio):.3f} med{median(ratio):.2f} max{max(ratio):.2f} tot={sum(r['nfcn'] + r['ngrad'] for r in R)}"
        )
print("OLD 449")
for m in ("default", "twice"):
    for v in vs:
        g = lambda r: r["valid"] and r["reached"]
        R = {k: r for k, r in O[v].items() if k[2] == m}
        B = {k: O["base"][k] for k in R}
        ratio = [R[k]["nfcn"] / B[k]["nfcn"] for k in R]
        print(
            f"{m:8}{v:14} ok={sum(map(g, R.values()))} gain={[k[1] for k in R if g(R[k]) and not g(B[k])]} lost={[k[1] for k in R if not g(R[k]) and g(B[k])]} valid={sum(r['valid'] for r in R.values())} acc={sum(r['accurate'] for r in R.values())} acc&notreached={sum(r['accurate'] and r['valid'] and not r['reached'] for r in R.values())} calls x{sum(ratio) / len(ratio):.3f} med{median(ratio):.2f}"
        )
