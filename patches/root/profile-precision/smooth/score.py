"""Score the two standalone builds against the exact convex profiles."""

import csv
import math
import sys
from collections import Counter
from pathlib import Path


def poisson_delta(count, t):
    z = t / math.sqrt(count)
    # Use the exponential series close to zero to avoid cancellation.
    if abs(z) < 1e-4:
        return count * z * z * (1.0 + z / 3.0 + z * z / 12.0)
    return 2.0 * count * (math.expm1(z) - z)


def cross(left, right, f):
    assert f(left) <= 0 <= f(right), (left, right, f(left), f(right))
    for _ in range(55):
        middle = (left + right) / 2
        if f(middle) < 0:
            left = middle
        else:
            right = middle
    return (left + right) / 2


class Profile:
    def __init__(self, key):
        (
            self.count,
            self.offset,
            coupling,
            distance,
            self.bounded,
            self.shifted,
            self.single,
        ) = map(int, key.split("/"))
        self.a = coupling / 100
        self.b = 0.5
        self.distance = distance / 100

    def g(self, r):
        return poisson_delta(self.count, r) if self.count else r * r

    def residual(self, x, y):
        return (
            max(0.0, self.a * x + self.b * y - self.distance) if self.bounded else 0.0
        )

    def xy(self, x, y):
        return x * x + y * y + self.g(self.residual(x, y))

    def optimum(self, coordinate, index):
        slopes = (self.a, self.b)
        q = slopes[index] * coordinate - self.distance
        b = slopes[1 - index]
        if not self.bounded or q <= 0:
            return 0.0
        if not self.count:
            return -b * q / (1.0 + b * b)
        root_count = math.sqrt(self.count)

        def derivative(u):
            return u + b * root_count * math.expm1(max(0.0, q + b * u) / root_count)

        return cross(-q / b, 0.0, derivative)

    def one(self, coordinate, index):
        other = self.optimum(coordinate, index)
        x, y = (coordinate, other) if index == 0 else (other, coordinate)
        return self.xy(x, y)

    def upper(self, index):
        return cross(0.0, 1.0, lambda z: self.one(z, index) - 1.0)


def read(path):
    result = {}
    with path.open(newline="") as stream:
        for key, operation, *values in csv.reader(stream):
            record = result.setdefault(key, {})
            if operation == "minos":
                operation += values.pop(0)
            assert operation not in record
            record[operation] = values
    return result


def corners(row):
    vertices = tuple(zip(map(float, row[6::2]), map(float, row[7::2]), strict=True))
    assert len(vertices) == int(row[0])
    return vertices


def full(row):
    points = corners(row)
    return len(points) == len(set(points)) == 8 and all(
        math.isfinite(z) for point in points for z in point
    )


def compare(keys, base, quartic, detail=False):
    totals = Counter()
    examples = []
    for key in keys:
        model = Profile(key)
        a, b = base[key], quartic[key]
        totals["models"] += 1
        totals["parent valid"] += int(a["fit"][0])
        totals["parent covariance status 3"] += int(
            a["fit"][0] == "1" and a["fit"][1] == "3"
        )
        totals["parent differs"] += a["fit"] != b["fit"]
        totals["record differs"] += a != b

        for variant, record in [("base", a), ("quartic", b)]:
            for operation, row in record.items():
                group = operation.rstrip("01")
                calls = tuple(
                    map(int, row[{"fit": 6, "minos": 6, "contour": 1}[group] :][:5])
                )
                actual, reported, nonfinite, outside, overflow = calls
                totals[variant, group, "calls"] += actual
                totals[variant, group, "mismatch"] += actual != reported
                totals[variant, group, "nonfinite"] += nonfinite
                totals[variant, group, "outside"] += outside
                totals[variant, group, "overflow"] += overflow

        if "contour" not in a:
            assert "contour" not in b
            continue
        x, y, n = map(float, a["fit"][3:6])
        residual = n - model.distance + model.a * x + model.b * y
        parent_gap = x * x + y * y + model.g(residual)
        totals["worst parent level"] = max(totals["worst parent level"], parent_gap)
        reference = (-1.0, model.upper(0)), (-1.0, model.upper(1))
        for index in range(2):
            lo = a[f"minos{index}"]
            hi = b[f"minos{index}"]
            for side, exact in enumerate(reference[index]):
                old, new = int(lo[side]), int(hi[side])
                totals["base sides"] += old
                totals["quartic sides"] += new
                totals["old lost sides"] += old and not new
                totals["old changed sides"] += (
                    old and new and lo[4 + side] != hi[4 + side]
                )
                totals["new sides"] += new and not old
                if old:
                    x = float(lo[4 + side])
                    coordinate = abs((x - exact) / exact)
                    level = abs(model.one(x, index) - 1.0)
                    totals["worst old side level"] = max(
                        totals["worst old side level"], level
                    )
                    totals["old side >3%"] += max(coordinate, level) > 0.03
                if new and not old:
                    x = float(hi[4 + side])
                    coordinate = abs((x - exact) / exact)
                    level = abs(model.one(x, index) - 1.0)
                    totals["new side refined"] += int(hi[2 + side])
                    totals["worst new side level"] = max(
                        totals["worst new side level"], level
                    )
                    totals["worst new side coordinate"] = max(
                        totals["worst new side coordinate"], coordinate
                    )
                    totals["new side >3%"] += max(coordinate, level) > 0.03
                    examples.append(
                        (level, key, f"endpoint {index}/{side}", coordinate, x, exact)
                    )

        lo, hi = a["contour"], b["contour"]
        old, new = full(lo), full(hi)
        totals["base contours"] += old
        totals["quartic contours"] += new
        totals["lost complete contours"] += old and not new
        totals["changed complete contours"] += old and new and lo[6:] != hi[6:]
        totals["new contours"] += new and not old
        for variant, row in [("base", lo), ("quartic", hi)]:
            if full(row):
                level = max(abs(model.xy(x, y) - 1.0) for x, y in corners(row))
                totals[variant, "worst contour"] = max(
                    level, totals[variant, "worst contour"]
                )
                totals[variant, "contour >3%"] += level > 0.03
                if variant == "quartic" and not old:
                    totals["worst new contour"] = max(
                        level, totals["worst new contour"]
                    )
                    totals["new contour >3%"] += level > 0.03
                    examples.append((level, key, "new contour", row[1], lo[1]))

    for k, v in totals.items():
        print(f"{k}: {v:.10g}")
    if detail:
        for example in sorted(examples, reverse=True)[:12]:
            print(example)


def check_oracle():
    gaussian = Profile("0/64/90/60/1/0/1")
    q = 2 * gaussian.a - gaussian.distance
    assert math.isclose(gaussian.one(2.0, 0), 4.0 + q * q / (1.0 + gaussian.b**2))
    assert math.isclose(gaussian.upper(1), 1.0, abs_tol=1e-14)
    for distance, expected in {
        5: (0.96423043737997728, 0.91407520769485887),
        20: (0.99105821305469393, 0.96143796204798235),
    }.items():
        # These roots were computed independently at 65-digit precision.
        poisson = Profile(f"1/64/35/{distance}/1/0/1")
        for index, exact in enumerate(expected):
            upper = poisson.upper(index)
            other = poisson.optimum(upper, index)
            x, y = (upper, other) if index == 0 else (other, upper)
            residual = poisson.residual(x, y)
            free_slope = poisson.b if index == 0 else poisson.a
            assert residual > 0.0
            assert abs(other + free_slope * math.expm1(residual)) < 1e-14
            assert abs(upper - exact) < 1e-14
            assert poisson.one(-1.0, index) == 1.0
    free = Profile("1/64/35/5/0/0/1")
    assert free.one(1.0, 0) == free.one(1.0, 1) == 1.0


def main():
    check_oracle()
    directory = Path(sys.argv[1])
    base = read(directory / "base.csv")
    quartic = read(directory / "profile-quartic.csv")
    assert base.keys() == quartic.keys()
    if len(sys.argv) > 2:
        key = sys.argv[2]
        model = Profile(key)
        for index in range(2):
            upper = model.upper(index)
            print(f"Exact endpoints for coordinate {index}: {-1.0:.16g}, {upper:.16g}")
        compare([key], base, quartic)
        return
    for single in (1, 0):
        keys = [k for k in base if Profile(k).single == single]
        print(f"\nsingle={single} (all cases)")
        compare(keys, base, quartic, detail=True)
        for count in (0, 1, 4, 16):
            panel = [k for k in keys if Profile(k).count == count]
            print(f"\ncount={count} single={single}")
            compare(panel, base, quartic)
        for bounded in (0, 1):
            panel = [k for k in keys if Profile(k).bounded == bounded]
            print(f"\nbounded={bounded} single={single}")
            compare(panel, base, quartic)


if __name__ == "__main__":
    main()
