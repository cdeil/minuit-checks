"""early.py TRACE FIXED BASE OLD: can MIGRAD see from its states that it stops too early? Applies rule.md."""

import json
import math
import sys
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

TRACE, FIXED, BASE, OLD = map(Path, sys.argv[1:5])


def read(path):
    return [json.loads(line) for line in open(path)]


best = defaultdict(lambda: math.inf)


def lower(key, r):
    for v in (r["fval"], r["ref"]):
        if v is not None and v == v:
            best[key] = min(best[key], v)


for part in ("corpus", "collections"):
    for r in read(OLD / f"{part}.jsonl"):
        if part == "collections" and (r["mode"] != "numerical" or r["n"] > 24 or r["kind"] != "least squares"):
            continue
        lower((part, r["problem"], r["limits"]), r)
    for folder in (FIXED, BASE, TRACE):
        for r in read(folder / f"{part}.jsonl"):
            lower((r["suite"], r["problem"], r["limits"]), r)

rows = [r for part in ("corpus", "collections") for r in read(TRACE / f"{part}.jsonl") if not r["side"]]
first = {(r["suite"], r["key"]): r for r in read(FIXED / "corpus.jsonl") + read(FIXED / "collections.jsonl") if r["method"] == "M"}


def scores(r):
    t = r["stages"][-1].get("trace") if r["stages"] else None
    if not t or len(t) < 2:
        return None
    joined = []  # states with an unchanged F are one state, with the last EDM
    for f, edm, _ in t:
        if joined and f == joined[-1][0]:
            joined[-1][1] = edm
        else:
            joined.append([f, edm])
    if len(joined) < 2 or not all(math.isfinite(e) and e > 0 for _, e in joined[-6:]):
        return None
    fk, ek = joined[-1]
    s1 = (joined[-2][0] - fk) / joined[-2][1]
    s2 = max((f - fk) / e for f, e in joined[-6:-1])
    goal = r["stages"][-1]["goal"]
    return {"S1": s1, "S2": s2, "S3": ek * max(s2, 1), "S4": ek, "S5": ek / goal}


data, none, same = [], 0, 0
for r in rows:
    gap = r["fval"] - best[r["suite"], r["problem"], r["limits"]]
    if not r["valid"]:
        continue
    kind = "right" if abs(gap) < 0.01 else "early" if r.get("drop", 0) > 0.01 else "other"
    s = scores(r)
    if s is None:
        none += 1
        continue
    o = first.get((r["suite"], r["key"]))
    same += o is not None and o["valid"] and abs(o["fval"] - r["fval"]) < 1e-9 * (1 + abs(r["fval"]))
    data.append((zlib.crc32(r["problem"].encode()) % 2, kind, s, r))

print(f"fits {len(rows)}, valid {len(data) + none}, without scores {none}, same end as in the first run {same}")
for half in (0, 1):
    c = {k: sum(1 for h, kind, _, _ in data if h == half and kind == k) for k in ("right", "early", "other")}
    print(f"half {half}: {c}, problems {len({r['problem'] for h, _, _, r in data if h == half})}")


def auc(pos, neg):
    allv = np.concatenate([pos, neg])
    rank = allv.argsort().argsort() + 1.0
    for v in np.unique(allv):  # ties get the mean rank
        sel = allv == v
        rank[sel] = rank[sel].mean()
    return (rank[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def pick(name, half):
    return {k: np.array([s[name] for h, kind, s, _ in data if h == half and kind == k]) for k in ("right", "early", "other")}


print("\n| Score | Threshold from the even half | Even half: early flagged | right flagged | Odd half: early flagged | right flagged | other minimum flagged | Area under the curve, odd half |")
print("|---|---:|---:|---:|---:|---:|---:|---:|")
flagged = {}
for name in ("S1", "S2", "S3", "S4", "S5"):
    even, odd = pick(name, 0), pick(name, 1)
    allowed = int(0.02 * len(even["right"]))
    thr = np.sort(even["right"])[::-1][allowed]  # flag: score above thr; at most 2 % of the right fits lie above
    fe, fr = (even["early"] > thr).sum(), (even["right"] > thr).sum()
    oe, orr, oo = (odd["early"] > thr).sum(), (odd["right"] > thr).sum(), (odd["other"] > thr).sum()
    flagged[name] = (oe, len(odd["early"]), orr, len(odd["right"]))
    print(f"| {name} | {thr:.3g} | {fe} of {len(even['early'])} ({100 * fe / max(len(even['early']), 1):.0f} %) | {fr} of {len(even['right'])} ({100 * fr / len(even['right']):.1f} %) "
          f"| {oe} of {len(odd['early'])} ({100 * oe / max(len(odd['early']), 1):.0f} %) | {orr} of {len(odd['right'])} ({100 * orr / len(odd['right']):.1f} %) | {oo} of {len(odd['other'])} | {auc(odd['early'], odd['right']):.3f} |")  # fmt: skip

print()
base = flagged["S4"][0]
for name in ("S1", "S2", "S3", "S5"):
    oe, ne, orr, nr = flagged[name]
    ok = oe >= 0.5 * ne and orr <= 0.03 * nr and oe >= 1.5 * base
    print(f"{name}: at least 50 % of the early fits {oe >= 0.5 * ne}, at most 3 % of the right fits {orr <= 0.03 * nr}, 1.5 times S4 {oe >= 1.5 * base} -> separates: {ok}")

print("\nQuantiles of the scores, all valid fits (10 %, 50 %, 90 %):")
for name in ("S1", "S2", "S3", "S4", "S5"):
    line = []
    for k in ("right", "early", "other"):
        v = np.array([s[name] for _, kind, s, _ in data if kind == k])
        line.append(f"{k} " + " ".join(f"{q:.3g}" for q in np.quantile(v, [0.1, 0.5, 0.9])))
    print(f"{name}: " + "; ".join(line))
