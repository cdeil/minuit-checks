"""Table of what was verified: summary.py"""

import json
from collections import Counter
from pathlib import Path

refs = json.loads((Path(__file__).parent / "references.json").read_text())
print("| Collection | Problems | Confirmed | Least squares | With limits | Parameters | Minimum as published | Lower one found | Not reached | More than one minimum |")
print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for s in dict.fromkeys(k.split("/")[0] for k in refs):
    all_ = [r for k, r in refs.items() if k.startswith(s + "/")]
    ok = [r for r in all_ if r["status"] == "ok"]
    p = Counter(r.get("published") for r in ok)
    dims = [r["dim"] for r in ok]
    print(f"| `{s}` | {len(all_)} | {len(ok)} | {sum(r['points'] is not None for r in ok)} | {sum(r['limits'] for r in ok)} | {min(dims)} to {max(dims)} | {p['same']} | {p['lower found']} | {p['not reached']} | {sum(bool(r.get('other minima')) for r in ok)} |")
print(len(refs), "problems,", sum(r["status"] == "ok" for r in refs.values()), "confirmed\n")
for k, r in refs.items():
    if r["status"] != "ok" or r.get("published") in ("lower found", "not reached"):
        print(f"{k}: {r['status']}" + (f", published {r['fdoc']:.7g}, found {r['fbest']:.7g}" if r.get("published") in ("lower found", "not reached") else ""))
