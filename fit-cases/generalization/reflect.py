"""Add one reflected start on variables bounded on both sides, including after a valid fit."""

import math


def solve(p):
    n = len(p.start) - len(p.fixed)
    reserve = 12 + 8 * n + n * (n - 1) // 2
    normal = "gradient" if p.gradient else "once"
    strict = "tight-gradient" if p.gradient else "tight"
    method = normal if p.precision or p.remaining < 2 * reserve else strict
    first = p.fit(method)
    alternate = list(p.start)
    for i, (lo, hi) in enumerate(p.bounds):
        if i in p.fixed or lo is None or hi is None:
            continue
        if not (math.isfinite(lo) and math.isfinite(hi)):
            continue
        x = lo + (hi - p.start[i])
        if math.isfinite(x):
            alternate[i] = max(lo, min(hi, x))
    retry = p.remaining >= reserve and tuple(alternate) != p.start
    if retry and p.fit(method, start=alternate)["valid"]:
        return
    if not first["valid"] and p.remaining >= reserve:
        p.fit("default")
