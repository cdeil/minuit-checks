"""Count nonfinite FCN inputs and compare all other fields in the paired sample."""

import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "validation-1231"))
import precise
from sample_grid import shards


def instrument():
    source = precise.source()

    def replace(key, replacement):
        nonlocal source
        if source.count(key) != 1:
            raise ValueError(f"Unexpected probe layout for {key}")
        source = source.replace(key, replacement)

    replace(
        "mutable long calls = 0;",
        "mutable long calls = 0;\n   mutable long nonfinite = 0;",
    )
    replace(
        "      ++calls;",
        "      ++calls;\n      nonfinite += std::any_of(p.begin(), p.end(), [](double x) { return !std::isfinite(x); });",
    )
    replace(
        "      int minosOk",
        "      long nonfiniteMinos = 0, nonfiniteContour = 0;\n      int minosOk",
    )
    replace(
        "         const long minosStart = fcn.calls;",
        "         const long minosStart = fcn.calls;\n         const long minosNonfiniteStart = fcn.nonfinite;",
    )
    replace(
        "         const long contourStart = fcn.calls;",
        "         nonfiniteMinos = fcn.nonfinite - minosNonfiniteStart;\n         const long contourStart = fcn.calls;\n         const long contourNonfiniteStart = fcn.nonfinite;",
    )
    replace(
        "         const auto &points = contour();",
        "         nonfiniteContour = fcn.nonfinite - contourNonfiniteStart;\n         const auto &points = contour();",
    )
    replace(
        '      std::fprintf(stderr, "\\n");',
        '      std::fprintf(stderr, "|NONFINITE %ld %ld\\n", nonfiniteMinos, nonfiniteContour);',
    )
    return "#include <algorithm>\n" + source


def read(line, index, counters, label):
    body, delimiter, extra = line.partition(b"|NONFINITE ")
    if not delimiter:
        raise ValueError(f"Missing counts at {index}")
    fields, valid = precise.parse(body, index)
    minos, contour = map(int, extra.split())
    counters[label + " nonfinite MINOS calls"] += minos
    counters[label + " nonfinite contour calls"] += contour
    counters[label + " valid MIGRAD"] += valid
    if valid:
        side = precise.minos(fields)
        for k in ("minos_calls", "minos_reported"):
            counters[label + " " + k] += int(side[k])
        _, report, actual, *_ = fields["CONTOUR"].split()
        counters[label + " contour_reported"] += int(report)
        counters[label + " contour_calls"] += int(actual)
        counters[label + " MINOS count mismatch"] += (
            side["minos_calls"] != side["minos_reported"]
        )
        counters[label + " contour count mismatch"] += report != actual
    return fields, valid


def paired(a, b, fits):
    counters = Counter()
    with a.open("rb") as left, b.open("rb") as right:
        for i, (before, after) in enumerate(zip(left, right, strict=True)):
            x, valid = read(before, i, counters, "base")
            y, ok = read(after, i, counters, "trial")
            counters["records"] += 1
            counters["any result difference"] += x != y
            counters["different MIGRAD"] += x["MIGRAD"] != y["MIGRAD"]
            counters["lost valid MIGRAD"] += valid and not ok
            counters["gained valid MIGRAD"] += ok and not valid
            if valid and ok:
                old, new = precise.minos(x), precise.minos(y)
                for key in old:
                    counters["different " + key] += old[key] != new[key]
                c, d = x["CONTOUR"].split(), y["CONTOUR"].split()
                counters["different contour result"] += c[3:] != d[3:]
                counters["different contour counters"] += c[1:3] != d[1:3]
                for key in ("HESSE", "POST"):
                    counters["different " + key] += x[key] != y[key]
    if counters["records"] != fits:
        raise ValueError("Incomplete panel")
    return counters


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fits", type=int, default=12000)
    parser.add_argument("--trial", default="profile-check-start")
    args = parser.parse_args()
    total = Counter()
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        tmp = Path(scratch).resolve()
        src = tmp / "probe.cxx"
        src.write_text(instrument())
        exes = [precise.build(name, src, tmp) for name in ("base", args.trial)]
        for shard in shards(True):
            a, b = [precise.run(exe, tmp, shard, args.fits) for exe in exes]
            current = paired(a, b, args.fits)
            print(shard, json.dumps(current, sort_keys=True), flush=True)
            total.update(current)
            a.unlink()
            b.unlink()
    print("TOTAL", json.dumps(total, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
