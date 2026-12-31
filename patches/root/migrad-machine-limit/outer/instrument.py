"""Prepare private source overlays and recover the original probe's model parameters."""

import argparse
from pathlib import Path


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected a unique source in ROOT 5a24534344 for {old!r}")
    return source.replace(old, new)


def variants(root, output):
    source = root / "base/math/minuit2"
    header = (source / "inc/Minuit2/MnStrategy.h").read_text()
    header = replace_once(
        header,
        "   friend class MnContours;",
        "   friend class MnContours;\n   friend class VariableMetricBuilder;",
    )
    header = replace_once(
        header,
        "   unsigned int fHessNCyc;",
        "   unsigned int fHessNCyc;\n   bool fProfile = false;",
    )
    include = output / "include/Minuit2"
    include.mkdir(parents=True, exist_ok=True)
    (include / "MnStrategy.h").write_text(header)

    strategy = (source / "src/MnStrategy.cxx").read_text()
    strategy = replace_once(
        strategy,
        "   return MnStrategy(std::max(0, int(fStrategy - 1)));",
        "   MnStrategy lower(std::max(0, int(fStrategy - 1)));\n   lower.fProfile = true;\n   return lower;",
    )
    (output / "MnStrategy.cxx").write_text(strategy)

    builder = (source / "src/VariableMetricBuilder.cxx").read_text()
    stop = "            if (edm >= machineLimit) {"
    (output / "retry.cxx").write_text(
        replace_once(
            builder,
            stop,
            "            if (edm >= machineLimit || (!strategy.fProfile && ipass == 0 && edm > 10 * edmval)) {",
        )
    )

    guard = replace_once(
        builder,
        "   bool iterate = false;",
        "   bool iterate = false;\n   bool retryAtMachineLimit = false;",
    )
    guard = replace_once(
        guard,
        "      if (min.Error().Dcovar() > strategy.HessianRecomputeThreshold()) {",
        "      if (retryAtMachineLimit || min.Error().Dcovar() > strategy.HessianRecomputeThreshold()) {",
    )
    guard = replace_once(
        guard,
        "         if (edm > edmval) {",
        """         if (retryAtMachineLimit) {
            if (!st.Error().IsAccurate() || !std::isfinite(edm)) {
               min.Add(st, FunctionMinimum::MnAboveMaxEdm);
               return min;
            }
            break;
         }

         if (edm > edmval) {""",
    )
    guard = replace_once(
        guard,
        stop,
        """            retryAtMachineLimit = !strategy.fProfile && ipass == 0 && edm > 10 * edmval && edm < machineLimit;
#ifdef CAP
            retryAtMachineLimit = retryAtMachineLimit && machineLimit <= CAP * (10 * edmval);
#endif
            if (edm >= machineLimit || retryAtMachineLimit) {""",
    )
    (output / "guard.cxx").write_text(guard)


def geometry(output):
    probe = Path(__file__).resolve().parents[1] / "probes/machine_limit.cxx"
    source = probe.read_text()
    source = replace_once(
        source, '   std::printf("fit\\tkind', '   if (false) std::printf("fit\\tkind'
    )
    hook = '      if (eps > 0 && mode != "exact" && mode != "zero")'
    source = replace_once(
        source,
        hook,
        r"""      std::printf("%d %d %u %a", k, fcn.kind, n, double(fcn.offset));
      for (unsigned i = 0; i < n; ++i)
         std::printf(" %a %a %a", double(fcn.a[i]), double(fcn.c[i]), double(fcn.b[i]));
      std::printf("\n");
      continue;
"""
        + hook,
    )
    (output / "geometry.cxx").write_text(source)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("validation", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    variants(args.validation, args.output)
    geometry(args.output)
