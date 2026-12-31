"""Summarize comparable FCN coordinates and endpoints against ROOT."""

import argparse
import csv
from itertools import takewhile
from math import isclose
from pathlib import Path


def first_equal(calls_a, calls_b, close=False):
    pairs = zip(calls_a, calls_b)
    if close:
        return sum(
            1
            for _ in takewhile(
                lambda pair: (
                    len(pair[0]) == len(pair[1])
                    and all(
                        isclose(a, b, rel_tol=1e-12, abs_tol=1e-13)
                        for a, b in zip(*pair, strict=True)
                    )
                ),
                pairs,
            )
        )
    return sum(1 for _ in takewhile(lambda pair: pair[0] == pair[1], pairs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="+", type=Path)
    args = parser.parse_args()
    results = {}
    traces = {}
    for path in args.output:
        with path.open(newline="") as source:
            for row in csv.reader(source, delimiter="\t"):
                if row and row[0] == "RESULT":
                    _, engine, case, valid, fval, edm, nfcn, actual, *_ = row
                    assert nfcn == actual, row
                    results[engine, case] = valid, float(fval), float(edm), int(nfcn)
                elif row and row[0] == "FCN":
                    _, engine, case, i, *point = row
                    trace = traces.setdefault((engine, case), [])
                    assert int(i) == len(trace), row
                    trace.append(tuple(map(float, point)))
    print("engine,case,valid,fval,edm,calls,exact_prefix,near_prefix")
    for (engine, case), (valid, fval, edm, nfcn) in sorted(results.items()):
        trace = traces[engine, case]
        ref = traces["root", case]
        assert len(trace) == nfcn
        print(
            engine,
            case,
            valid.lower(),
            f"{fval:.12g}",
            f"{edm:.12g}",
            nfcn,
            first_equal(trace, ref),
            first_equal(trace, ref, close=True),
            sep=",",
        )


if __name__ == "__main__":
    main()
