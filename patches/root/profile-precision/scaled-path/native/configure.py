"""Generate parent-only test instrumentation from the pinned standalone sources."""

import sys
from pathlib import Path

path = Path(sys.argv[1])
root = path / "standalone/base/math/minuit2/src"


def generate(source_path, target_path, edits):
    source = source_path.read_text()
    for before, after in edits:
        assert source.count(before) == 1, (source_path, before, source.count(before))
        source = source.replace(before, after, 1)
    Path(target_path).write_text(source)


generate(
    root / "Numerical2PGradientCalculator.cxx",
    "numerical.cxx",
    [
        (
            '#include "./MPIProcess.h"',
            '#include "./MPIProcess.h"\n#include "native.hxx"',
        ),
        (
            "   double dfmin = 8. * eps2 * (std::fabs(fcnmin) + fFcn.Up());",
            """   double dfmin = 8. * eps2 * (std::fabs(fcnmin) + fFcn.Up());
   const auto settings = native_center::settings;
   const double noise = eps * (std::fabs(fcnmin) + fFcn.Up());
   const bool adjusted = settings.radius != 0. && eps >= 1.e-8 && eps <= 1.e-4 &&
                         noise > 0. && noise <= 0.003 * fFcn.Up();
   if (adjusted)
      dfmin = 8. * noise;""",
        ),
        (
            "         if (trafo.Parameter(trafo.ExtOfInt(i)).HasLimits()) {",
            """         if (adjusted) {
            // Radius in units of the local diagonal standard error.
            const double radius = settings.radius > 0. ? settings.radius
                                  : -settings.radius * std::cbrt(noise / fFcn.Up());
            const double scale = std::sqrt(2. * fFcn.Up() /
                                           (std::fabs(g2(i)) + MnMachinePrecision{}.Eps()));
            step = radius * scale;
         }
         if (trafo.Parameter(trafo.ExtOfInt(i)).HasLimits()) {""",
        ),
        (
            "         double stpmin = std::max(vrysml, 8. * std::fabs(eps2 * x(i)));",
            """         const double coordinateEps2 = adjusted ? MnMachinePrecision{}.Eps2() : eps2;
         double stpmin = std::max(vrysml, 8. * std::fabs(coordinateEps2 * x(i)));""",
        ),
        (
            "         g2(i) = (fs1 + fs2 - 2. * fcnmin) / step / step;",
            """         g2(i) = (fs1 + fs2 - 2. * fcnmin) / step / step;
         if (adjusted && settings.richardson) {
            x(i) = xtf + 2. * step;
            const double fplus = mfcnCaller(x);
            x(i) = xtf - 2. * step;
            const double fminus = mfcnCaller(x);
            x(i) = xtf;
            if (std::isfinite(fplus) && std::isfinite(fminus))
               grd(i) = (4. * grd(i) - (fplus - fminus) / (4. * step)) / 3.;
         }""",
        ),
    ],
)

generate(
    root / "MnHesse.cxx",
    "hesse.cxx",
    [
        (
            '#include "./MPIProcess.h"',
            '#include "./MPIProcess.h"\n#include "native.hxx"',
        ),
        (
            "   double aimsag = std::sqrt(prec.Eps2()) * (std::fabs(amin) + mfcn.Up());",
            """   double aimsag = std::sqrt(prec.Eps2()) * (std::fabs(amin) + mfcn.Up());
   const auto settings = native_center::settings;
   const double noise = prec.Eps() * (std::fabs(amin) + mfcn.Up());
   const bool adjusted = settings.hessian > 0 && prec.Eps() >= 1.e-8 && prec.Eps() <= 1.e-4 &&
                         noise > 0. && noise <= 0.003 * mfcn.Up();
   if (adjusted)
      aimsag = settings.hessian >= 5 ? std::max(80. * noise, 0.08 * mfcn.Up())
                                      : std::max(32. * noise, 0.04 * mfcn.Up());""",
        ),
        (
            "      double dmin = 8. * prec.Eps2() * (std::fabs(xtf) + prec.Eps2());",
            """      const double coordinateEps2 = adjusted ? MnMachinePrecision{}.Eps2() : prec.Eps2();
      double dmin = 8. * coordinateEps2 * (std::fabs(xtf) + coordinateEps2);""",
        ),
        (
            "      double d = std::fabs(gst(i));\n      if (d < dmin)",
            """      double d = std::fabs(gst(i));
      if (adjusted && g2(i) > 0.)
         d = std::sqrt(2. * aimsag / g2(i));
      if (adjusted && settings.hessian >= 6 && st.Error().InvHessian()(i, i) > 0.) {
         const double radius = settings.hessian == 6 ? 0.36 : 0.5;
         d = radius * std::sqrt(2. * mfcn.Up() * st.Error().InvHessian()(i, i));
      }
      if (adjusted && hasLimits)
         d = std::min(d, 0.25);
      if (d < dmin)""",
        ),
        (
            "         grd(i) = (fs1 - fs2) / (2. * d);",
            """         grd(i) = (fs1 - fs2) / (2. * d);
         if (adjusted && settings.hessian >= 2 && settings.richardson) {
            x(i) = xtf + 2. * d;
            const double fplus = mfcnCaller(x);
            x(i) = xtf - 2. * d;
            const double fminus = mfcnCaller(x);
            x(i) = xtf;
            if (std::isfinite(fplus) && std::isfinite(fminus))
               grd(i) = (4. * grd(i) - (fplus - fminus) / (4. * d)) / 3.;
         }""",
        ),
        (
            "         if (std::fabs((d - dlast) / d) < strat.HessianStepTolerance())",
            """         if (adjusted && settings.hessian >= 6)
            break;
         if (std::fabs((d - dlast) / d) < strat.HessianStepTolerance())""",
        ),
        (
            "   if (strat.RefineGradientInHessian()) {",
            """   if (adjusted && settings.hessian >= 3)
      grd = st.Gradient().Grad();
   else if (!(adjusted && settings.hessian >= 2) && strat.RefineGradientInHessian()) {""",
        ),
        (
            "   bool doCentralFD = strat.HessianCentralFDMixedDerivatives();",
            """   bool doCentralFD = adjusted || strat.HessianCentralFDMixedDerivatives();""",
        ),
    ],
)

generate(
    root / "VariableMetricBuilder.cxx",
    "builder.cxx",
    [
        (
            '#include "Minuit2/VariableMetricBuilder.h"',
            '#include "Minuit2/VariableMetricBuilder.h"\n#include "native.hxx"',
        ),
        (
            "   MinimumState s0 = result.back();",
            """   MinimumState s0 = result.back();
   unsigned plateauMoves = 0;""",
        ),
        (
            """      auto pp = lsearch(fcn, s0.Parameters(), step, gdel, prec);

      // <= needed for case 0 <= 0
      if (std::fabs(pp.Y() - s0.Fval()) <= std::fabs(s0.Fval()) * prec.Eps()) {""",
            """      const auto settings = native_center::settings;
      const double noise = prec.Eps() * (std::fabs(s0.Fval()) + fcn.Up());
      const bool adjusted = settings.line > 0 && !fcn.Fcn().HasGradient() && prec.Eps() >= 1.e-8 &&
                            prec.Eps() <= 1.e-4 && noise > 0. && noise <= 0.003 * fcn.Up();
      MnMachinePrecision linePrec = prec;
      if (adjusted)
         linePrec.SetPrecision(0.0625 * prec.Eps());
      auto pp = lsearch(fcn, s0.Parameters(), step, gdel, linePrec);
      auto noImprovement = [&]() {
         return std::fabs(pp.Y() - s0.Fval()) <= std::fabs(s0.Fval()) * linePrec.Eps();
      };

      // At a rounded plateau, test the native Newton proposal against the
      // measured value and the gradient residual using the same Hessian.
      std::optional<FunctionGradient> plateauGradient;
      if (adjusted && settings.line >= 2 && noImprovement() && gdel >= -8. * noise && edm > edmval &&
          plateauMoves < 2 && fcn.NumOfCalls() + 16 * step.size() + 1 < maxfcn) {
         MnFcnCaller call{fcn};
         const MnAlgebraicVector point(s0.Vec() + step);
         const double value = pp.X() == 1. ? pp.Y() : call(point);
         const double allowed = settings.line == 2 ? 0. : noise;
         if (std::isfinite(value) && value <= s0.Fval() + allowed) {
            MinimumParameters proposal(point, value);
            auto gradient = gc(proposal, s0.Gradient());
            const double trialEdm = Estimator().Estimate(gradient, s0.Error());
            const double trialSlope = inner_product(step, gradient.Vec());
            if (trialEdm >= 0. && trialEdm <= 0.25 * s0.Edm() &&
                std::abs(trialSlope) <= 0.5 * std::abs(gdel)) {
               pp = MnPoint(1., value);
               plateauGradient = std::move(gradient);
               ++plateauMoves;
            }
         }
      }

      // <= needed for case 0 <= 0
      if (noImprovement() && !plateauGradient) {""",
        ),
        (
            "      FunctionGradient g = gc(p, s0.Gradient());",
            """      FunctionGradient g = plateauGradient ? *plateauGradient : gc(p, s0.Gradient());""",
        ),
        (
            "      MinimumError e = ErrorUpdator().Update(s0, p, g);",
            """      MinimumError e = plateauGradient ? s0.Error() : ErrorUpdator().Update(s0, p, g);""",
        ),
        ("#include <cmath>", "#include <cmath>\n#include <optional>"),
    ],
)

generate(
    path / "trialmodule.cxx",
    "nativemodule.cxx",
    [
        (
            '#include "Minuit2/MnSimplex.h"',
            '#include "Minuit2/MnSimplex.h"\n#include "Minuit2/MnHesse.h"\n#include "native.hxx"',
        ),
        (
            "   int retryParent = 0;",
            """   int retryParent = 0;
   double tolerance = 0.1;
   double radius = 0.;
   int richardson = 0;
   int hessian = 0;
   int retryNative = 0;
   int line = 0;
   int restart = 0;""",
        ),
        ('"OOOOOddOO|IpOd"', '"OOOOOddOO|IpOdddiiiii"'),
        (
            "&reference, &contourUp))",
            """&reference, &contourUp,
                         &tolerance, &radius, &richardson, &hessian, &retryNative, &line, &restart))""",
        ),
        (
            """         if (reference == Py_None)
            return MnMigrad(f, state, MnStrategy{strategy})();""",
            """         if (reference == Py_None) {
            const native_center::Scope active(restart ? native_center::Settings{} :
                                                       native_center::Settings{radius, bool(richardson), hessian, line});
            return MnMigrad(f, state, MnStrategy{strategy})(0, restart ? 0.1 : tolerance);
         }""",
        ),
        (
            """         fit = MnMigrad(f, simplex.UserState(), MnStrategy{2})();""",
            """         const native_center::Scope active(retryNative ? native_center::Settings{radius, bool(richardson), hessian, line}
                                                           : native_center::Settings{});
         fit = MnMigrad(f, simplex.UserState(), MnStrategy{2})(0, retryNative ? tolerance : 0.1);""",
        ),
        (
            "      const auto &parent = fit.UserState();",
            """      if (restart && fit.IsValid() && precision >= 1.e-8 && precision <= 1.e-4 &&
          !f.HasGradient() && fit.UserState().CovarianceStatus() == 3 && !fit.HasMadePosDefCovar()) {
         const auto &original = fit.UserState();
         const auto &cov = original.Covariance();
         const auto coordinates = original.Params();
         const double noise = precision * (std::abs(fit.Fval()) + f.Up());
         bool eligible = noise > 0. && noise <= 0.003 * f.Up() && coordinates.size() <= 8;
         for (unsigned i = 0; i < coordinates.size() && eligible; ++i) {
            const auto &axis = original.Parameter(i);
            const double sigma = std::sqrt(cov(i, i));
            eligible = sigma > 0. && std::isfinite(sigma) &&
               (!axis.HasLowerLimit() || coordinates[i] - axis.LowerLimit() > 0.5 * sigma) &&
               (!axis.HasUpperLimit() || axis.UpperLimit() - coordinates[i] > 0.5 * sigma);
            for (unsigned j = 0; j < i && eligible; ++j)
               eligible = std::abs(cov(i, j)) < 0.98 * std::sqrt(cov(i, i) * cov(j, j));
         }
         if (eligible && restart >= 2) {
            const double first = f(coordinates);
            ++parentFunctionCalls;
            for (unsigned repeat = 0; repeat < 6 && eligible; ++repeat) {
               eligible = f(coordinates) == first;
               ++parentFunctionCalls;
            }
         }
         if (eligible) {
            const int fitHesse = hessian >= 6 ? 0 : hessian;
            const native_center::Scope active({radius, bool(richardson), fitHesse, line});
            const auto proposal = MnMigrad(f, original, MnStrategy{strategy})(0, tolerance);
            parentFunctionCalls += proposal.NFcn();
            if (proposal.IsValid() && proposal.UserState().CovarianceStatus() == 3 &&
                !proposal.HasMadePosDefCovar() && proposal.Fval() <= fit.Fval() + noise) {
               fit = proposal;
               if (hessian >= 4) {
                  const native_center::Scope refresh({radius, bool(richardson), hessian, line});
                  // FunctionMinimum copies share state. Keep the approved proposal independent of the trial.
                  FunctionMinimum refreshed(proposal.Seed(), proposal.States(), proposal.Up());
                  MnHesse(MnStrategy{strategy})(f, refreshed);
                  parentFunctionCalls += refreshed.NFcn() - proposal.NFcn();
                  if (refreshed.IsValid() && refreshed.UserState().CovarianceStatus() == 3 &&
                      !refreshed.HasMadePosDefCovar())
                     fit = refreshed;
               }
            }
         }
      }
      const auto &parent = fit.UserState();""",
        ),
        (
            """      return Check(Py_BuildValue("(NNNN)", parentRow.release(), sides.release(), vertices.release(),
                                 contourCalls.release())).release();""",
            """      const auto &cov = parent.Covariance();
      std::vector<double> matrix;
      if (parent.HasCovariance()) {
         for (unsigned i = 0; i < cov.Nrow(); ++i)
            for (unsigned j = 0; j < cov.Nrow(); ++j)
               matrix.push_back(cov(i, j));
      }
      auto details = Check(Py_BuildValue("(Ndii)", Tuple(matrix).release(), parent.Precision().Eps(),
                           fit.HasMadePosDefCovar(), fit.HasReachedCallLimit()));
      return Check(Py_BuildValue("(NNNNN)", parentRow.release(), sides.release(), vertices.release(),
                                 contourCalls.release(), details.release())).release();""",
        ),
        ('"_trial", nullptr', '"_native", nullptr'),
        ("PyInit__trial(void)", "PyInit__native(void)"),
    ],
)
