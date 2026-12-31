import os
from pathlib import Path

src_dir = Path(os.environ["MINUIT_BASE"]) / "base/math/minuit2"
src = (src_dir / "src/MnHesse.cxx").read_text()
hgc = (src_dir / "src/HessianGradientCalculator.cxx").read_text()
hgc_header = (src_dir / "inc/Minuit2/HessianGradientCalculator.h").read_text()


def replace(data, old, new):
    assert data.count(old) == 1, old
    return data.replace(old, new)


# Optional first probe. Preserve every existing HGC stopping criterion and its output.
hgc_header = replace(
    hgc_header,
    "   const MnFcn &Fcn() const",
    """   struct Probe {
      double step = 0.;
      double plus = 0.;
      double minus = 0.;
   };
   std::pair<FunctionGradient, MnAlgebraicVector>
   DeltaGradient(const MinimumParameters &, const FunctionGradient &, Probe *) const;

   const MnFcn &Fcn() const""",
)
hgc = replace(
    hgc,
    """   // calculate gradient for Hessian
""",
    """   return DeltaGradient(par, Gradient, nullptr);
}

std::pair<FunctionGradient, MnAlgebraicVector>
HessianGradientCalculator::DeltaGradient(const MinimumParameters &par, const FunctionGradient &Gradient,
                                         Probe *probes) const
{
   // calculate gradient for Hessian
""",
)
hgc = replace(
    hgc,
    """         x(i) = xtf;
""",
    """         x(i) = xtf;
         if (probes && j == 0)
            probes[i] = {d, fs1, fs2};
""",
)
Path("include/Minuit2").mkdir(exist_ok=True, parents=True)
Path("include/Minuit2/HessianGradientCalculator.h").write_text(hgc_header)
Path("HessianGradientCalculator.cxx").write_text(hgc)

prep = """   const double fscale = std::abs(amin) + mfcn.Up();
   const double uncertain = 128. * prec.Eps() * fscale;
   const bool stableCenter = std::abs(amin - st.Parameters().Fval()) <= uncertain;
   const bool singleRank = (MPIProcess::GetMPIGlobalSize() <= 1);
"""

# When accepting new diagonal probes, preserve the relationship of dirin to yy
# in the original forward mixed difference. Keep the separately refined gradient.
accept = """      const double trialSag = 0.5 * ((p.plus - amin) + (p.minus - amin));
      const double trialG2 = (2. * trialSag / p.step) / p.step;
      if (!(trialSag > uncertain && std::isfinite(trialG2)))
         continue;
ACCEPT_RULE
      g2(i) = trialG2;
      vhmat(i, i) = trialG2;
      dirin(i) = p.step;
      yy(i) = p.plus;
      if (!strat.RefineGradientInHessian()) {
         grd(i) = 0.5 * (p.plus - p.minus) / p.step;
         gst(i) = p.step;
      }
"""

axis_loop = """   for (unsigned int i = 0; i < n && stableCenter && singleRank; ++i) {
      const double priorSag = 0.5 * g2(i) * dirin(i) * dirin(i);
      if (!(priorSag > std::max(0.01 * mfcn.Up(), 25. * uncertain)))
         continue;
AXIS_PROBE
AXIS_ACCEPT
   }
"""

reuse_axis = """      const HessianGradientCalculator::Probe &p = probes[i];
      if (!(p.step > 0. && p.step <= 0.21 * dirin(i)))
         continue;"""

extra_axis = """      const auto remaining = maxcalls >= mfcn.NumOfCalls() ? maxcalls - mfcn.NumOfCalls() : 0U;
      if (remaining < mixedCalls + 2)
         break;
      const double orig = x(i);
      const double minStep = 8. * prec.Eps2() * (std::abs(orig) + prec.Eps2());
      const double step = std::max(minStep, TRIAL_STEP);
      if (!(step <= 0.21 * dirin(i)) || orig + step == orig || orig - step == orig)
         continue;
      x(i) = orig + step;
      const double plus = mfcnCaller(x);
      x(i) = orig - step;
      const double minus = mfcnCaller(x);
      x(i) = orig;
      const HessianGradientCalculator::Probe p{step, plus, minus};"""

mixed_marker = "   // off-diagonal Elements\n"

for variant in ["reuse", "reusecompare", "ratio", "target", "central", "stablearith"]:
    data = src
    if variant in {"central", "stablearith"}:
        if variant == "central":
            data = replace(
                data,
                "   bool doCentralFD = strat.HessianCentralFDMixedDerivatives();",
                "   bool doCentralFD = true;",
            )
        else:
            data = replace(
                data,
                "(fs1 + amin - yy(i) - yy(j)) / ",
                "((fs1 - yy(i)) - (yy(j) - amin)) / ",
            )
            data = replace(
                data, "(fs1 - fs2 - fs3 + fs4)", "((fs1 - fs2) - (fs3 - fs4))"
            )
    else:
        data = replace(
            data,
            "   if (strat.RefineGradientInHessian()) {",
            prep + "   if (strat.RefineGradientInHessian()) {",
        )
        if variant.startswith("reuse"):
            data = replace(
                data,
                "   if (strat.RefineGradientInHessian()) {",
                "   std::vector<HessianGradientCalculator::Probe> probes(n);\n"
                "   if (strat.RefineGradientInHessian()) {",
            )
            data = replace(
                data,
                "FunctionGradient gr = hgc(st.Parameters(), FunctionGradient(grd, g2, gst));",
                """FunctionGradient gr = hgc.DeltaGradient(st.Parameters(), FunctionGradient(grd, g2, gst),
                                              stableCenter && singleRank ? probes.data() : nullptr).first;""",
            )
            axis = reuse_axis
            budget = ""
        else:
            trial_step = (
                "0.1 * dirin(i)"
                if variant == "ratio"
                else (
                    "std::min(0.2 * dirin(i), std::sqrt(2. * std::max(1e-4 * mfcn.Up(), 8. * uncertain) / g2(i)))"
                )
            )
            axis = extra_axis.replace("TRIAL_STEP", trial_step)
            budget = """   const std::uint64_t mixedCalls = n > 0
      ? std::uint64_t(n) * (n - 1) / 2 * (strat.HessianCentralFDMixedDerivatives() ? 4 : 1)
      : 0;
"""
            data = replace(
                data,
                '#include "Math/Util.h"\n',
                '#include "Math/Util.h"\n\n#include <cstdint>\n',
            )
        rule = (
            """      if (std::abs(trialG2 / g2(i) - 1.) < 0.02)
         continue;"""
            if variant == "reusecompare"
            else ""
        )
        loop = axis_loop.replace("AXIS_PROBE", axis).replace(
            "AXIS_ACCEPT", accept.replace("ACCEPT_RULE", rule)
        )
        data = replace(data, mixed_marker, budget + loop + "\n" + mixed_marker)
    Path(variant + ".cxx").write_text(data)

# Second forward corner at the opposite signs cancels odd total degree. When
# the two differ beyond tolerance, complete the four-corner central stencil.
for variant in ["sym", "symcheck"]:
    data = replace(
        src,
        '#include "Math/Util.h"\n',
        '#include "Math/Util.h"\n\n#include <cstdint>\n',
    )
    data = replace(
        data,
        "\n   MnAlgebraicVector yy(n);",
        "\n   MnAlgebraicVector yy(n), yyMinus(n);",
    )
    data = replace(
        data,
        "\n         yy(i) = fs1;\n",
        "\n         yy(i) = fs1;\n         yyMinus(i) = fs2;\n",
    )
    data = replace(data, mixed_marker, prep + "\n" + mixed_marker)
    data = replace(
        data,
        """            vhmat(i, j) = elem;
            x(j) -= dirin(j);""",
        """            const auto futurePairs = std::uint64_t(n) * (n - 1) / 2 - in - 1;
            const auto callsLeft = [&] {
               return maxcalls >= mfcn.NumOfCalls() ? maxcalls - mfcn.NumOfCalls() : 0U;
            };
            const double curvI = g2(i) * dirin(i) * dirin(i) / 2.;
            const double curvJ = g2(j) * dirin(j) * dirin(j) / 2.;
            if (stableCenter && singleRank && callsLeft() >= futurePairs + 1 &&
                std::max(curvI, curvJ) > std::max(0.01 * mfcn.Up(), 25. * uncertain)) {
               const double plusI = x(i);
               const double plusJ = x(j);
               x(i) = st.Vec()(i) - dirin(i);
               x(j) = st.Vec()(j) - dirin(j);
               const double fmm = mfcnCaller(x);
               const double other = ((fmm - yyMinus(i)) - (yyMinus(j) - amin)) / (dirin(i) * dirin(j));
               CHECK
               x(i) = plusI;
               x(j) = plusJ;
            }
            vhmat(i, j) = elem;
            x(j) -= dirin(j);""",
    )
    check = """const double fwd = ((fs1 - yy(i)) - (yy(j) - amin)) / (dirin(i) * dirin(j));
               if (std::isfinite(other) && std::isfinite(fwd))
                  elem = (fwd + other) / 2.;"""
    if variant == "symcheck":
        check += """
               const double scale = std::sqrt(g2(i)) * std::sqrt(g2(j));
               if (callsLeft() >= futurePairs + 2 && std::abs(fwd - other) > 0.02 * scale) {
                  x(j) = plusJ;
                  const double fmp = mfcnCaller(x);
                  x(i) = plusI;
                  x(j) = st.Vec()(j) - dirin(j);
                  const double fpm = mfcnCaller(x);
                  const double central = ((fs1 - fpm) - (fmp - fmm)) / (4. * dirin(i) * dirin(j));
                  if (std::isfinite(central))
                     elem = central;
               }"""
    Path(variant + ".cxx").write_text(data.replace("CHECK", check))
