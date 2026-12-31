"""Rescore small restart searches. Use the same input vectors on both engines."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np
from iminuit import Minuit

from cases import basins
from run import Counter, starts

CASES = {c.name: c for c in basins()}
N = 24


def prepare(path):
    with path.open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        for c in CASES.values():
            for seed in range(1, 9):
                for i, x in enumerate(starts(c, seed, N)):
                    assert c.inside(x)
                    for grad in (0, 1):
                        writer.writerow([c.name, seed, i, grad, *x])


def python_replay(path, out):
    with path.open() as stream, out.open("w") as dest:
        writer = csv.writer(dest, lineterminator="\n")
        for name, seed, i, grad, *x in csv.reader(stream):
            c = CASES[name]
            count = Counter(float("inf"))
            gradient = count.wrap(c, c.grad, "grad") if int(grad) else None
            m = Minuit(count.wrap(c, c.f, "value"), list(map(float, x)), grad=gradient)
            m.errors[:] = c.step
            m.limits[:] = c.bounds
            for j in c.fixed:
                m.fixed[j] = True
            m.migrad(ncall=1200, iterate=1, use_simplex=False)
            m.hesse()
            assert (m.nfcn, m.ngrad, count.outside) == (count.nfcn, count.ngrad, 0)
            writer.writerow(
                [name, seed, i, grad, int(m.valid), m.fval, m.nfcn, m.ngrad, *m.values]
            )


def score(name, valid, fval, x):
    c = CASES[name]
    x = np.array(x, dtype=float)
    assert c.inside(x)
    value = c.f(x)
    np.testing.assert_allclose(value, float(fval), atol=1e-10, rtol=1e-12)
    return bool(valid and c.reached(x, value))


def paired(path, output, julia):
    groups = defaultdict(list)
    with path.open() as stream, output.open() as results:
        for inputs, row in zip(csv.reader(stream), csv.reader(results), strict=True):
            name, seed, _index, grad, *_ = inputs
            if julia:
                assert row[0] == name and row[1] == "local" and row[5] == seed
                assert int(row[2] == "true") == int(grad)
                valid, fval, n, g, x = (
                    row[9] == "true",
                    row[10],
                    row[12],
                    row[13],
                    row[16:],
                )
            else:
                assert row[:4] == inputs[:4]
                valid, fval, n, g, x = (
                    bool(int(row[4])),
                    row[5],
                    row[6],
                    row[7],
                    row[8:],
                )
            ok = score(name, valid, fval, x)
            groups[name, int(grad), seed].append(
                (not valid, float(fval), ok, int(n), int(g))
            )
    return groups


def native(path):
    groups = {}
    with path.open() as stream:
        for r in csv.DictReader(stream):
            if r["restarts_per_round"] != "24" or r["perturb"] != "1.0":
                continue
            name, g, seed = r["case"], int(r["gradient"] == "true"), r["seed"]
            p = [r[k] for k in ("x", "y", "z", "w") if r[k] is not None]
            ok = score(name, r["valid"] == "true", r["fval"], p)
            groups[name, g, seed] = (ok, int(r["total_fcn"]), int(r["total_grad"]))
    return groups


def aggregate(groups):
    assert len(groups) == 64
    out = {}
    for key, fits in groups.items():
        assert len(fits) == N + 1
        best = min(fits, key=lambda entry: entry[:2])
        out[key] = (best[2], sum(f[3] for f in fits), sum(f[4] for f in fits))
    return out


def report(results):
    print(
        "| Case | Gradient | Engine and search | Pass / 8 | Median FCN | Median grad |"
    )
    print("|---|---|---|---:|---:|---:|")
    for case in CASES:
        for g in (0, 1):
            for label, table in results:
                rows = [table[case, g, str(s)] for s in range(1, 9)]
                print(
                    f"| {case} | {'yes' if g else 'no'} | {label} | {sum(r[0] for r in rows)} | {median(r[1] for r in rows):g} | {median(r[2] for r in rows):g} |"
                )


def translations(path, heldout=False):
    results = defaultdict(list)
    local = {}
    original = Path(__file__).resolve().parents[1] / "ports/multistart-results.csv"
    with original.open() as stream:
        known = {
            (r["case"], r["seed"], r["gradient"]): r
            for r in csv.DictReader(stream)
            if r["method"] == "local"
            or (r["restarts_per_round"] == "24" and r["perturb"] == "1.0")
        }
    with path.open() as stream:
        for r in csv.DictReader(stream):
            name, shift = r["case"].split("@")
            if shift == "0" and not heldout:
                assert known[name, r["seed"], r["gradient"]] == {**r, "case": name}
            p = [
                float(r[k]) - (0 if j in CASES[name].fixed else int(shift))
                for j, k in enumerate(("x", "y", "z", "w"))
                if r[k] is not None
            ]
            c = CASES[name]
            for i, (x, (low, high)) in enumerate(zip(p, c.bounds, strict=True)):
                # Subtracting the shift can move a point a few ulps outside its box.
                assert low - 5e-14 <= x <= high + 5e-14
                p[i] = min(high, max(low, x))
            ok = score(name, r["valid"] == "true", r["fval"], p)
            key = name, r["gradient"], shift
            if r["method"] == "local":
                local[key] = float(r["fval"])
            else:
                results[key].append(
                    (
                        ok,
                        int(r["total_fcn"]),
                        int(r["total_grad"]),
                        r["valid"] == "true",
                    )
                )
    samples = 64 if heldout else 8
    assert len(results) == (8 if heldout else 32)
    assert all(len(v) == samples for v in results.values())
    print(
        f"\n| Case | Gradient | Shift | Local value | Valid / {samples} | Pass / {samples} | Median FCN | Median grad |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for (name, g, shift), rows in results.items():
        print(
            f"| {name} | {'yes' if g == 'true' else 'no'} | {shift} | {local[name, g, shift]:.6g} | {sum(r[3] for r in rows)} | {sum(r[0] for r in rows)} | {median(r[1] for r in rows):g} | {median(r[2] for r in rows):g} |"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--action", choices=("prepare", "python", "report"), required=True
    )
    parser.add_argument("--version", default="stable")
    parser.add_argument("--extra", action="append", default=[])
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    path = args.folder / "starts.csv"
    if args.action == "prepare":
        prepare(path)
    elif args.action == "python":
        python_replay(path, args.folder / (args.version + ".csv"))
    else:
        fits = [
            (
                "iminuit " + tag,
                aggregate(paired(path, args.folder / (tag + ".csv"), False)),
            )
            for tag in [args.version, *args.extra]
        ]
        fits.append(
            ("Julia shared", aggregate(paired(path, args.folder / "julia.csv", True)))
        )
        fits.append(
            (
                "Julia adaptive",
                native(
                    Path(__file__).resolve().parents[1] / "ports/multistart-results.csv"
                ),
            )
        )
        report(fits)
        if (args.folder / "translation.csv").is_file():
            translations(args.folder / "translation.csv")
        if (args.folder / "translation-heldout.csv").is_file():
            translations(args.folder / "translation-heldout.csv", heldout=True)


if __name__ == "__main__":
    main()
