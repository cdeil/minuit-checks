"""Largest change of a point when a covariance with a negative EDM is dropped, and the second fits that change."""

from collections import Counter
from followups import pairs, stages

F = lambda v: float.fromhex(v.decode())
shift, sides, calls, again = 0.0, 0.0, Counter(), []
for shard, i, x, o in pairs(["negative-seed-edm"], 12000, 3, base="seed-edm"):
    y = o["negative-seed-edm"]
    if x == y:
        continue
    s, t = stages(x)[1], stages(y)[1]
    if s["AGAIN"] != t["AGAIN"]:
        a, b = s["AGAIN"].split(), t["AGAIN"].split()
        again.append((shard, i, a[1], round(F(a[2]), 5), b[1], round(F(b[2]), 5)))
    if s.get("CONTOUR") != t.get("CONTOUR"):
        a, b = s["CONTOUR"].split(), t["CONTOUR"].split()
        assert a[2] == b[2]
        calls[int(b[1]) - int(a[1])] += 1
        shift = max([shift, *(abs(F(p) - F(q)) for p, q in zip(a[3:], b[3:]))])
    if s.get("MINOS") != t.get("MINOS"):
        a, b = s["MINOS"].split(), t["MINOS"].split()
        assert a[1:9] == b[1:9]
        sides = max([sides, *(abs(F(p) - F(q)) for p, q in zip(a[10:13], b[10:13]))])
print(
    "contour points move by at most",
    shift,
    "MINOS values",
    sides,
    "more calls per contour",
    sorted(calls.items()),
)
print(*again, sep="\n")
