"""Add trace observations to the guarded and optional two-start crossing source copies."""

import argparse
import re
from pathlib import Path

TRACE = r"""
namespace {
void TraceFit(const char *label, const FunctionMinimum &fit)
{
   const auto &state = fit.UserState();
   std::fprintf(stderr, "FIT %s %d %d %d %d %d %.17g %.17g", label, fit.IsValid(),
                fit.IsAboveMaxEdm(), fit.HasReachedCallLimit(), state.CovarianceStatus(),
                fit.NFcn(), fit.Fval(), fit.Edm());
   for (double value : state.Params())
      std::fprintf(stderr, " %.17g", value);
   std::fputc('\n', stderr);
}
void TraceStart(unsigned par, double direction, double aim)
{
   std::fprintf(stderr, "CROSS %u %d %.17g\n", par, direction > 0. ? 1 : -1, aim);
}
void TraceExit(const char *label, unsigned calls)
{
   std::fprintf(stderr, "EXIT %s %u\n", label, calls);
}
void TraceValue(const char *label, double value)
{
   std::fprintf(stderr, "VALUE %s %.17g\n", label, value);
}
} // namespace
"""


def insert_after(source, key, observation):
    if source.count(key) != 1:
        raise ValueError(f"Expected a single {key!r}")
    return source.replace(key, key + observation)


def instrument(source):
    source = insert_after(
        source, '#include "Minuit2/FunctionMinimum.h"', "\n#include <cstdio>"
    )
    source = insert_after(source, "namespace Minuit2 {\n", TRACE)
    source = insert_after(
        source,
        "   bool refined = false;",
        "\n   TraceStart(par[0], pdir[0], aim);",
    )
    for key, label in (
        ("auto first = migrad(maxcalls, tolerance);", "native"),
        ("auto result = retry(remaining, tolerance);", "retry"),
        ("auto second = fresh(maxcalls ? maxcalls - count : 0u, tolerance);", "second"),
        ("auto final = Minimize(verify, refined, nfcn, maxcalls, mgr_tlr);", "verify"),
        ("auto fit = Minimize(nearby, refined, nfcn, maxcalls, 0.5);", "nearby"),
        (
            "auto minimum = Minimize(free, refined, nfcn, maxcalls, mgr_tlr);",
            "released",
        ),
    ):
        if label == "second" and key not in source:
            continue
        variable = key.split()[1]
        source = insert_after(source, key, f'\n      TraceFit("{label}", {variable});')
    source = re.sub(
        r"(?m)^([ ]+)((?:FunctionMinimum )?(min[012]) = Minimize\(migrad, refined, nfcn, maxcalls, mgr_tlr\);)$",
        r'\1\2\n\1TraceFit("path", \3);',
        source,
    )
    replacements = {
        "!(std::abs(final.Fval() - aim) < tlf)": "endpoint-refit",
        "cov.Nrow() != state.VariableParameters()": "cov-shape",
        "!(state.Covariance()(i, i) <= 9.0 * cov(i, i))": "cov-ratio",
        "(p.HasUpperLimit() && value > p.UpperLimit()))": "probe-outside-bounds",
        "!(rise > 0.1 && rise < 4.0)": "probe-rise",
        "maximum > 1.6 * minimum": "probe-asymmetry",
        "!(sign * (fit.Fval() - aim) > tlf + std::abs(fit.Edm()))": "nearby-bracket",
    }
    values = {
        "cov-ratio": "state.HasCovariance() && cov(i, i) > 0. ? state.Covariance()(i, i) / cov(i, i) : -1.",
        "probe-rise": "rise",
        "probe-asymmetry": "maximum / minimum",
    }
    lines = source.splitlines()
    stamps = [0 for _ in replacements]
    for i, line in enumerate(lines):
        if re.fullmatch(r"\s*return MnCross\(fState, nfcn\);", line):
            previous = " ".join(lines[max(i - 3, 0) : i])
            stage = "path"
            for k, (hint, label) in enumerate(replacements.items()):
                if hint in previous:
                    stage = label
                    stamps[k] += 1
                    break
            value = (
                f'TraceValue("{stage}", {values[stage]}), ' if stage in values else ""
            )
            lines[i] = line.replace(
                "return MnCross(", f'return {value}TraceExit("{stage}", nfcn), MnCross('
            )
        elif line.strip() == "return MnCross(a, final.UserState(), nfcn, true);":
            lines[i] = line.replace(
                "return MnCross(", 'return TraceExit("recovered", nfcn), MnCross('
            )
    if set(stamps) != {1}:
        raise ValueError(dict(zip(replacements.values(), stamps)))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    args.output.write_text(instrument(args.source.read_text()))
