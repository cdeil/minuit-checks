"""Independently pair numeric results and physical endpoints against double MINOS."""

import json
import math
import sys
from collections import Counter
from pathlib import Path


def load(path):
    with open(path) as stream:
        return {
            (kind, i, single): rest
            for kind, i, single, *rest in map(json.loads, stream)
        }


folder = Path(sys.argv[1])
count = int(sys.argv[2])
if count < 1:
    raise ValueError("No seeds")
base = load(folder / "likelihood-base.jsonl")
trial = load(folder / "likelihood-scaled-stop.jsonl")
if base.keys() != trial.keys() or len(base) != 6 * count:
    raise ValueError("Incomplete panel")
for n in sorted({min(100, count), count}):
    for family in ("gauss", "expdecay", "poisson"):
        c = Counter()
        worst = (0.0, None)
        for i in range(n):
            key = family, i, True
            dual = family, i, False
            a, b = base[key], trial[key]
            if base[dual] != trial[dual] or a[0] != b[0]:
                raise ValueError(("changed parent or default precision", key))
            if not a[0][0]:
                c["unfit"] += 1
                continue
            c["eligible"] += len(a[1])
            for typ, val in (("old", a), ("new", b)):
                c["fit"] += val[0][-1][0] if typ == "old" else 0
                c[typ] += sum(lo[0] and hi[0] for _, lo, hi, _ in val[1])
                c[typ + "-calls"] += val[0][-1][0] + sum(t[-1][0] for t in val[1])
                c[typ + "-contour"] += len({tuple(p) for p in val[2]}) == 8
                c[typ + "-contour-fcn"] += val[3][0]
                c[typ + "-nf"] += val[3][2] + sum(t[-1][2] for t in val[1])
                c[typ + "-undercount"] += sum(t[-1][0] - t[-1][-1] for t in val[1])
            if len(a[2]) == 8 and (a[2] != b[2] or len({tuple(p) for p in a[2]}) != 8):
                raise ValueError(("old contour changed", key))
            ref = base[dual]
            for (p, *old), (j, *new) in zip(a[1], b[1], strict=True):
                if p != j:
                    raise ValueError("misaligned")
                for direction in (0, 1):
                    lo, hi = old[direction], new[direction]
                    if lo[0]:
                        if lo != hi:
                            raise ValueError(("old side changed", key, p, direction))
                        c["kept"] += 1
                    elif hi[0]:
                        c["gain"] += 1
                        if not ref[0][0] or not ref[1][p][direction + 1][0]:
                            c["no ref"] += 1
                            continue
                        x = ref[1][p][direction + 1][2]
                        u = ref[0][4][p]
                        delta = abs((hi[2] - x) / (x - u))
                        if not math.isfinite(delta):
                            raise ValueError("nonfinite endpoint error")
                        c["over3"] += delta > 0.03
                        if delta > worst[0]:
                            worst = (delta, (i, p, direction))
        print(n, family, dict(c), "worst", worst)
