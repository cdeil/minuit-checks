"""Run from the check.sh working directory. Arguments are names of validated builds."""

import argparse
import concurrent.futures
import subprocess as sp
from pathlib import Path

from sample_grid import sample, shards, validate

root = Path(__file__).resolve().parents[1]
probes = root / "migrad-machine-limit/probes"
parser = argparse.ArgumentParser()
parser.add_argument("names", nargs="+")
parser.add_argument("--fits", type=int, default=12000)
parser.add_argument("--jobs", type=int, default=3)
parser.add_argument("--follow", action="store_true")
parser.add_argument("--quick", action="store_true")
args = parser.parse_args()
if args.fits <= 0 or args.jobs <= 0 or len(set(args.names)) != len(args.names):
    parser.error("Use positive sample and job counts and unique build names")
for name in args.names:
    validate(name)

out = Path("measure")
out.mkdir(exist_ok=True)
src = (probes / "machine_limit.cxx").read_text()
# Record a lossless floating-point representation of the minimum before MINOS or HESSE.
hook = "      int minosOk"
if src.count(hook) != 1:
    raise ValueError("Check probe insertion point")
src = src.replace(
    hook,
    r"""
      std::fprintf(stderr, "%d %d %d %ld %a %a %d %d", k, int(min.IsValid()), min.NFcn(), fcn.calls,
                   min.Fval(), min.Edm(), us.CovarianceStatus(), int(min.HasReachedCallLimit()));
      for (unsigned i = 0; i < n; ++i) {
         std::fprintf(stderr, " %a %a", us.Value(i), us.Error(i));
         if (us.HasCovariance())
            for (unsigned j = 0; j <= i; ++j)
               std::fprintf(stderr, " %a", us.Covariance()(i, j));
      }
      std::fprintf(stderr, "\n");
"""
    + hook,
)
(out / "exact.cxx").write_text(src)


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
            out / "exact.cxx",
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
    exe, shard = params
    (mode, eps, power), strategy = shard
    path = sample(exe.stem, shard, args.follow)
    action = "follow" if args.follow else "only"
    with (
        path.open("wb") as file,
        path.with_suffix(".states").open("wb") as err,
    ):
        sp.run(
            [exe, eps, str(args.fits), str(power), mode, str(strategy), action],
            stdout=file,
            stderr=err,
            check=True,
        )


def cases():
    for name in args.names:
        exe = build(name)
        for shard in shards(args.follow, args.quick):
            yield exe, shard


with concurrent.futures.ThreadPoolExecutor(args.jobs) as executor:
    list(executor.map(run, cases()))
