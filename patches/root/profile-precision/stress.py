"""Generate and score curved-valley profiles for binaries prepared with check.sh."""

import argparse
import concurrent.futures
import itertools
import subprocess as sp
from collections import Counter
from pathlib import Path

from quality import valleys

root = Path(__file__).resolve().parents[1]
src = root / "migrad-machine-limit/probes/valley.cxx"


def build(name):
    b = Path("bin") / name
    exe = out / (name + ".exe")
    sp.run(
        [
            "c++",
            "-std=c++17",
            "-O2",
            "-DMATHCORE_STANDALONE",
            "-DROOT_Math_VecTypes",
            "-I" + str(b / "inc"),
            "-Ibase/math/mathcore/inc",
            "-Ibase/core/foundation/inc",
            out / "valley.cxx",
            b / "lib/libMinuit2.a",
            b / "lib/libMinuit2Math.a",
            "-pthread",
            "-o",
            exe,
        ],
        check=True,
    )
    return exe


def run(params):
    exe, eps, st, scale = params
    path = out / f"{exe.stem}-{eps}-{st}-{scale}.valley"
    with path.open("w") as f:
        sp.run([exe, eps, str(st), str(scale), "follow"], check=True, stdout=f)


def score(name, eps, ref):
    results, maxima = Counter(), Counter()
    for i, scale in itertools.product(range(3), scales):
        path = out / f"{name}-{eps}-{i}-{scale}.valley"
        other = out / f"{ref}-{eps}-{i}-{scale}.valley"
        with path.open() as aa, other.open() as bb:
            for a, b, orig, now in zip(
                aa, bb, valleys(other), valleys(path), strict=True
            ):
                assert a.split("\t")[:6] == b.split("\t")[:6]
                results["total"] += 1
                results["changed"] += a != b
                for k in orig.keys() | now.keys():
                    if k not in now:
                        results[k + "_lost"] += 1
                        continue
                    results[k] += 1
                    if k not in orig:
                        results[k + "_new"] += 1
                        maxima["added_" + k] = max(maxima["added_" + k], now[k])
                    if now[k] > 0.03:
                        results[k + "_miss"] += 1
                        if k not in orig or orig[k] <= 0.03:
                            results[k + "_new_miss"] += 1
                            print("miss", name, eps, i, scale, k, now[k], a.strip())
    print(name, eps, dict(sorted(results.items())), dict(maxima), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--base", default="base")
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    out = Path("valleys")
    out.mkdir(exist_ok=True)
    scales = [1, 0.25, 0.035, 2.9]
    epsilons = ["1e-7", "0"]
    if not args.report:
        # Preserve the full double values at scoring thresholds.
        (out / "valley.cxx").write_text(
            src.read_text().replace("%.4g", "%.17g").replace("%.6g", "%.17g")
        )
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as executor:
            list(
                executor.map(
                    run,
                    itertools.product(
                        map(build, args.names), epsilons, range(3), scales
                    ),
                )
            )
    for name in args.names:
        if name != args.base:
            for eps in epsilons:
                score(name, eps, args.base)
