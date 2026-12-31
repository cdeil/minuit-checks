import math
import struct
import sys
from pathlib import Path


def load(path):
    rows = {}
    for line in Path(path).read_text().splitlines():
        field, ident, *data = line.split()
        rows[field, int(ident)] = data
    return rows


def loss(data, y, z=None):
    model, rounding, limits = map(int, data[:3])
    correlation, offset, scale = map(float, data[3:6])
    x = x_opt = correlation * y
    if limits == 1:
        x = max(-0.25, min(0.25, x))
    elif limits == 2:
        x = max(0.0, x)
    elif limits == 3:
        x = min(0.0, x)
    if z is None:
        z = -0.1 * y if model == 3 and data[-1] == "1" else 0.0

    e = x - x_opt
    y2 = y * y
    result = offset + scale * e * e + y2 + z * z
    if model in (1, 3):
        result += y2 * y2 * (-5 + 3 * y2)
    if model == 2:
        result += y2 * (y2 + 0.1 * e * e)
    if model == 3:
        result += z * 0.2 * y
    if rounding == 1:
        return struct.unpack("f", struct.pack("f", result))[0]
    if rounding == 2:
        return math.ldexp(round(math.ldexp(result, 16)), -16)
    return result


base = load(sys.argv[1])
for path in sys.argv[2:]:
    restored_sides = []
    restored_contours = []
    changed = load(path)
    assert base.keys() == changed.keys()
    for (field, ident), result in changed.items():
        data = changed["input", ident]
        fit = changed["fit", ident]
        before = base[field, ident]
        up = float(data[6])
        target = float(fit[4]) + up
        if field in ("lower", "upper") and result[3] == "1" and before[3] == "0":
            y = float(fit[10]) + (-1 if field == "lower" else 1) * float(result[17]) * (
                1 + float(result[7])
            )
            delta = abs(loss(data, y) - target) / up
            restored_sides.append((delta, field, ident))
        if field == "contour" and int(result[4]) == 10 and int(before[4]) != 10:
            pts = iter(map(float, result[5:]))
            delta = max(
                abs(loss(data, y, z) - target) / up
                for y, z in zip(pts, pts, strict=True)
            )
            restored_contours.append((delta, field, ident))
    assert all(math.isfinite(d) for d, *_ in restored_sides + restored_contours)
    print(path)
    for scores in [restored_sides, restored_contours]:
        print(
            "count",
            len(scores),
            "within 0.02",
            sum(row[0] <= 0.02 for row in scores),
            "largest errors",
            sorted(scores, reverse=True)[:5],
        )
