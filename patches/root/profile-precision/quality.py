"""Compare complete interval endpoints and the profile levels on the curved-valley grid."""

import math


def valleys(path):
    for line in path.open():
        g = line.strip().split("\t")
        _offset, a, c, *_start = map(float, g[0].split())
        x, y = map(float, g[4].split())
        if len(g) < 7:
            yield {}
            continue
        f = g[6].split()
        q = {}
        for key, index, center, left, right in (
            ("x", 0, x, -1 / math.sqrt(a), 1 / math.sqrt(a)),
            (
                "y",
                3,
                y,
                -1 / math.sqrt(c),
                1 / a + a / (4 * c) if c > a * a / 4 else 1 / math.sqrt(c),
            ),
        ):
            if f[index] == "1":
                lo = center + float(f[index + 1])
                hi = center + float(f[index + 2])
                q[key] = max(abs(lo / left - 1), abs(hi / right - 1))
        if f[6] == "1":
            q["contour"] = max(abs(float(p) - 1) for p in f[7].split(","))
        yield q
