"""Replay a validation shard and record lossless MIGRAD, MINOS, contour and HESSE results."""

import argparse
import os
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE = HERE.parents[1] / "root/migrad-machine-limit/probes/machine_limit.cxx"
DATA = Path.home() / "data/minuit-checks/tasks"


def instrument(source):
    def replace(marker, code):
        nonlocal source
        if source.count(marker) != 1:
            raise ValueError(f"Expected one insertion point: {marker}")
        source = source.replace(marker, code)

    source = '#include "Minuit2/ContoursError.h"\n' + source
    main = "int main(int argc, char **argv)"
    replace(
        main,
        r"""
void PrintState(const MnUserParameterState &s)
{
   std::fprintf(stderr, "%d %a %a %d %d", s.IsValid(), s.Edm(), s.Fval(), s.NFcn(), s.CovarianceStatus());
   const auto values = s.Params();
   for (unsigned i = 0; i < values.size(); ++i)
      std::fprintf(stderr, " %a %a", values[i], s.Error(i));
   if (s.HasCovariance())
      for (double value : s.Covariance().Data())
         std::fprintf(stderr, " %a", value);
}

void PrintError(const MinosError &e)
{
   std::fprintf(stderr, "%d %d %d %d %d %d %d %d %u %a %a %a ",
                e.LowerValid(), e.UpperValid(), e.AtLowerLimit(), e.AtUpperLimit(), e.AtLowerMaxFcn(), e.AtUpperMaxFcn(),
                e.LowerNewMin(), e.UpperNewMin(), e.NFcn(), e.Min(), e.Lower(), e.Upper());
   PrintState(e.LowerState());
   std::fprintf(stderr, " / ");
   PrintState(e.UpperState());
}

"""
        + main,
    )
    marker = "      int minosOk"
    replace(
        marker,
        r"""
      std::fprintf(stderr, "%d|MIGRAD %ld %d %d %d ", k, fcn.calls, min.IsValid(), min.IsAboveMaxEdm(),
                   min.HasReachedCallLimit());
      PrintState(us);
"""
        + marker,
    )
    marker = "         const MinosError me = MnMinos(fcn, min).Minos(0);"
    replace(marker, "         const long minosStart = fcn.calls;\n" + marker)
    replace(
        "         const auto points = MnContours(fcn, min)(0, 1, 8);",
        r"""
         std::fprintf(stderr, "|MINOS %ld ", fcn.calls - minosStart);
         PrintError(me);
         const long contourStart = fcn.calls;
         const auto contour = MnContours(fcn, min).Contour(0, 1, 8);
         const auto &points = contour();
         std::fprintf(stderr, "|CONTOUR %u %ld %zu", contour.NFcn(), fcn.calls - contourStart, points.size());
         for (auto [x, y] : points)
            std::fprintf(stderr, " %a %a", x, y);
""",
    )
    marker = "         MnUserParameterState h = MnHesse{}(fcn, us);"
    replace(
        marker,
        "         const long hesseStart = fcn.calls;\n"
        + marker
        + r"""
         std::fprintf(stderr, "|HESSE %ld ", fcn.calls - hesseStart);
         PrintState(h);
""",
    )
    marker = '      std::printf("%d\\t%d\\t%u'
    replace(marker, '      std::fprintf(stderr, "\\n");\n' + marker)
    return source


def replay(args, source, variant):
    build = args.builds / "bin" / variant
    executable = args.scratch / f"precise-{variant}"
    logs = (
        args.scratch
        / f"{args.mode}-{args.precision}-{args.power}-{args.strategy}-{variant}"
    )
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O2",
            "-DMATHCORE_STANDALONE",
            "-DROOT_Math_VecTypes",
            "-I" + str(build / "inc"),
            "-I" + str(args.builds / "base/math/mathcore/inc"),
            "-I" + str(args.builds / "base/core/foundation/inc"),
            str(source),
            str(build / "lib/libMinuit2.a"),
            str(build / "lib/libMinuit2Math.a"),
            "-pthread",
            "-o",
            str(executable),
        ],
        check=True,
    )
    summary = logs.with_name(logs.name + ".tsv")
    state = logs.with_name(logs.name + ".states")
    with summary.open("wb") as out, state.open("wb") as err:
        subprocess.run(
            [
                executable,
                args.precision,
                str(args.fits),
                str(args.power),
                args.mode,
                str(args.strategy),
                "follow",
            ],
            stdout=out,
            stderr=err,
            check=True,
        )
    return state


def compare(before, after, fits):
    counts = Counter()
    with before.open() as a, after.open() as b:
        for index, (old, new) in enumerate(zip(a, b, strict=True)):
            x = old.rstrip().split("|")
            y = new.rstrip().split("|")
            if x[0] != str(index) or x[0] != y[0]:
                raise ValueError(f"Output order differs on row {index}")
            counts["fits"] += 1
            old_stages = {stage.split()[0]: stage for stage in x[1:]}
            new_stages = {stage.split()[0]: stage for stage in y[1:]}
            for stage in old_stages.keys() | new_stages.keys():
                counts[stage] += old_stages.get(stage) != new_stages.get(stage)
    if counts["fits"] != fits:
        raise ValueError(f"Compared {counts['fits']} rows, expected {fits}")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variants", nargs="+", help="baseline variant first")
    parser.add_argument(
        "--builds",
        type=Path,
        default=Path(os.environ.get("MINUIT_CHECKS_BUILDS", DATA / "night-1231")),
    )
    parser.add_argument(
        "--scratch",
        type=Path,
        default=Path(os.environ.get("MINUIT_CHECKS_SCRATCH", DATA / "root-critic")),
    )
    parser.add_argument("--fits", type=int, default=12000)
    parser.add_argument("--precision", default="8.88e-16")
    parser.add_argument("--power", type=int, default=10)
    parser.add_argument("--strategy", type=int, default=2)
    parser.add_argument(
        "--mode", choices=("exact", "float", "zero", "noise"), default="exact"
    )
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    source = args.scratch / "precise-followups.cxx"
    source.write_text(instrument(PROBE.read_text()))
    baseline, *variants = args.variants
    before = replay(args, source, baseline)
    for variant in variants:
        after = replay(args, source, variant)
        counts = compare(before, after, args.fits)
        print(
            variant,
            {
                key: counts[key]
                for key in ("fits", "MIGRAD", "MINOS", "CONTOUR", "HESSE")
            },
            flush=True,
        )


if __name__ == "__main__":
    main()
