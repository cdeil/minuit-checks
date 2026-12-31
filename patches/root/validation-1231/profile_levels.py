"""Check lost, new and changed sides and contours against independently minimized profiles.

Run in a standalone scratch directory with the two measure.py --follow tables.
By default rerun rows where the rounded tables differ. With --all, replay every
case in hexadecimal, independent of any previous measurements.
"""

import argparse
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

import precise
from sample_grid import sample, shards


def profile(kind, a, b, fixed):
    """Bound the remaining minimization error using a quadratic lower bound."""
    n = len(fixed)
    a = np.asarray(a, dtype=float)
    if kind not in (0, 1, 2) or not 1 <= n <= len(a) or len(b) != len(a):
        raise ValueError("Invalid generated problem")
    h = np.asarray(10 * np.asarray(b[:-1], dtype=np.float32), dtype=float)
    # In Value<double>, 10*b is evaluated in float and T(0.1f)*a in double.
    q = float(np.float32(0.1)) * a
    links = np.asarray(b[:-1], dtype=float)
    if np.any(links < 0) or not np.all(a > 0):
        raise ValueError("Expected positive scales and nonnegative coupling")

    def cost(diff):
        value = a @ (diff**2)
        grad = 2 * a * diff
        curvature = a.copy()
        if kind == 2:
            e = diff[1:] - diff[:-1] ** 2
            value += h @ (e**2)
            grad[1:] += 2 * h * e
            grad[:-1] -= 4 * h * e * diff[:-1]
            curvature[:-1] -= 2 * h * e
        else:
            value += links @ (diff[:-1] * diff[1:])
            grad[1:] += links * diff[:-1]
            grad[:-1] += links * diff[1:]
            curvature[1:] -= links * 0.5
            curvature[:-1] -= links * 0.5
            if kind == 1:
                value += q @ (diff**4)
                grad += 4 * q * diff**3
        return float(value), grad[n:], curvature[n:]

    def f(t):
        return cost(np.concatenate((fixed, t)))[:2]

    t = np.zeros(len(a) - n)
    if len(t):
        t = minimize(f, t, jac=True, method="BFGS", options={"gtol": 1e-12}).x
    value, g, d = cost(np.concatenate((fixed, t)))
    # With increment v in the free coordinates, F(t+v) >= F(t)+g.v+d.v².
    # Completing squares bounds the distance from the global conditional minimum.
    if (
        not np.all(d > 0)
        or not np.isfinite(value)
        or not np.sum(g**2 / (4 * d)) < 1e-10
    ):
        raise ValueError(f"Inconclusive profile at {fixed} with g={g}, d={d}")
    return value


def changed(before, after, fits):
    rows = []
    i = -1
    with before.open("rb") as a, after.open("rb") as b:
        if next(a) != next(b):
            raise ValueError("Different headers")
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            if x != y:
                rows.append(i)
        if i + 1 != fits:
            raise ValueError("Wrong number of fits")
    return rows


def instrument(rows):
    key = "      if (eps > 0"
    code = precise.source()
    if code.count(key) != 1:
        raise ValueError("Check probe insertion point")
    if rows is not None:
        code = code.replace(
            key,
            "      if (!std::binary_search(active.begin(), active.end(), k)) continue;\n"
            + key,
        ).replace(
            "int main(",
            "#include <algorithm>\nconst std::vector<int> active = {"
            + ",".join(map(str, sorted(rows)))
            + "};\nint main(",
            1,
        )
    return code.replace(
        key,
        r"""      std::fprintf(stderr, "%d", fcn.kind);
      for (unsigned j = 0; j < n; ++j)
         std::fprintf(stderr, " %a %a %a", double(fcn.a[j]), double(fcn.b[j]), double(fcn.c[j]));
      std::fprintf(stderr, "#");
"""
        + key,
    )


def compare(x, y, i, counts, worst, *, allow_parent_change=False):
    params, left = x.split(b"#", 1)
    right_params, right = y.split(b"#", 1)
    if params != right_params:
        raise ValueError("Different samples")
    fields = params.split()
    kind = int(fields[0])
    a, b, c = np.array([float.fromhex(v.decode()) for v in fields[1:]]).reshape(-1, 3).T
    before, valid = precise.parse(left, i)
    after, ok = precise.parse(right, i)
    if not (valid and ok):
        counts["no paired minimum"] += 1
        return
    if before["MIGRAD"] != after["MIGRAD"]:
        if not allow_parent_change:
            raise ValueError(f"Different parent on {i}")
        counts["changed paired minimum"] += 1
    counts["changed record with paired minimum"] += 1
    old = precise.minos(before)
    new = precise.minos(after)

    def check_side(result, side, prefix):
        center, lo, hi = (float.fromhex(t.decode()) for t in result["error_values"])
        displacement = (lo, hi)[side]
        x = center - c[0] + displacement
        values = [profile(kind, a, b, [x + f * displacement]) for f in (-0.03, 0, 0.03)]
        label = prefix + "side"
        worst[label] = max(worst[label], abs(values[1] - 1))
        if not (x * (2 * side - 1) > 0 and values[0] < 1 < values[2]):
            counts[prefix + "wrong side or missed bracket"] += 1
            print(label, i, side, values)

    for side in range(2):
        then, now = (int(r["error_flags"][side]) for r in (old, new))
        if then and not now:
            counts["lost side"] += 1
            check_side(old, side, "lost ")
        elif now and not then:
            counts["new side"] += 1
            check_side(new, side, "")
        elif (
            then
            and now
            and (old["error_values"][0], old["error_values"][side + 1])
            != (new["error_values"][0], new["error_values"][side + 1])
        ):
            counts["changed valid side"] += 1
            check_side(old, side, "old ")
            check_side(new, side, "revised ")

    def check_contour(record, prefix):
        points = np.array([float.fromhex(t.decode()) for t in record]).reshape(8, 2)
        good = len(set(map(tuple, points))) == 8
        if not good:
            counts[prefix + "duplicate vertex"] += 1
        label = prefix + "vertex"
        for p in points:
            value = profile(kind, a, b, p - c[:2])
            counts[label if prefix else "new vertex"] += 1
            worst[label] = max(worst[label], abs(value - 1))
            if abs(value - 1) > 0.03:
                good = False
                counts[prefix + "missed level"] += 1
                print(label, i, p, value)
        outcome = "eight distinct vertices within 3%" if good else "failed contour check"
        counts[(prefix or "new ") + outcome] += 1

    first, second = [r["CONTOUR"].split()[4:] for r in (before, after)]
    if len(first) == 16 and len(second) != 16:
        counts["lost contour"] += 1
        check_contour(first, "lost ")
    elif len(first) == len(second) == 16 and first != second:
        counts["changed complete contour"] += 1
        check_contour(first, "old ")
        check_contour(second, "revised ")
    elif len(first) != 16 and len(second) == 16:
        counts["new contour"] += 1
        check_contour(second, "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--fits", type=int, default=12000)
    parser.add_argument(
        "--all", action="store_true", help="Replay every case without rounded tables"
    )
    parser.add_argument(
        "--allow-parent-change",
        action="store_true",
        help="Also compare the profile levels when both minima are valid but different",
    )
    args = parser.parse_args()
    if args.fits <= 0:
        parser.error("--fits must be positive")
    pairs = {}
    for shard in shards(True, False):
        if args.all:
            pairs[shard] = range(args.fits)
        else:
            tables = [sample(name, shard, True) for name in ("base", args.name)]
            pairs[shard] = set(changed(*tables, args.fits))
    rows = sorted({i for ids in pairs.values() for i in ids})
    print(
        len(rows),
        "distinct seeds on",
        sum(map(len, pairs.values())),
        "selected records",
    )
    if not rows:
        return
    with tempfile.TemporaryDirectory(dir=".") as tmp:
        out = Path(tmp)
        cpp = out / "probe.cxx"
        cpp.write_text(instrument(None if args.all else rows))
        exes = [precise.build(name, cpp, out) for name in ("base", args.name)]
        counts, worst = Counter(), Counter()
        for shard, selected in pairs.items():
            if not selected:
                continue
            tables = [precise.run(exe, out, shard, args.fits) for exe in exes]
            with tables[0].open("rb") as a, tables[1].open("rb") as b:
                for i, x, y in zip(rows, a, b, strict=True):
                    if i in selected and x != y:
                        compare(
                            x,
                            y,
                            i,
                            counts,
                            worst,
                            allow_parent_change=args.allow_parent_change,
                        )
        print(dict(counts), dict(worst))


if __name__ == "__main__":
    main()
