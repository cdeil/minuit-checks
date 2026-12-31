#include <Math/Functor.h>
#include <Minuit2/ContoursError.h>
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/Minuit2Minimizer.h>
#include <Minuit2/MnContours.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPosDef.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

namespace {

struct Function : FCNBase {
   enum Shape { Bowl, DoubleWell, Saddle, BoundedX, CoupledBowl };
   explicit Function(Shape shape) : fShape(shape) {}

   double Up() const override { return fUp; }
   double operator()(const std::vector<double> &p) const override
   {
      const auto x = p[0], y = p[1];
      const double x2 = x * x, y2 = y * y;
      double result;
      switch (fShape) {
      case DoubleWell: result = (x2 - 1.) * (x2 - 1.) + y2; break;
      case Saddle: result = x2 * x2 - x2 + y2; break;
      case BoundedX: result = 0.5 * (1. - std::exp(-x2)) + y2; break;
      case CoupledBowl: result = x2 + (y - 0.5 * x) * (y - 0.5 * x); break;
      default: result = x2 + y2; break;
      }
      if (fCalls++ == 0) {
         fFirst = p;
         fFirstValue = result;
      }
      return result;
   }
   Shape fShape;
   double fUp = 1.;
   mutable unsigned int fCalls = 0;
   mutable std::vector<double> fFirst;
   mutable double fFirstValue = 0.;
};

void Start()
{
   Function fcn(Function::DoubleWell);
   MnUserParameterState state;
   state.Add("x", 0.1, 0.1);
   state.Add("y", 0., 0.1, 0., 1.);
   auto minimum = MnMigrad(fcn, state)();
   const auto &seed = minimum.Seed();
   const auto seedValues = seed.Trafo()(seed.Parameters().Vec());
   std::cout << "start requested=" << state.Value(0) << ',' << state.Value(1)
             << " callback=" << fcn.fFirst[0] << ',' << fcn.fFirst[1] << " callback_fval=" << fcn.fFirstValue
             << " seed=" << seedValues[0] << ',' << seedValues[1] << " seed_fval=" << seed.Fval() << '\n';
#ifdef CHECK_SEED_START
   const auto initial = seed.EvaluatedStart();
   const auto values = seed.Trafo()(initial->Vec());
   std::cout << "start result=" << values[0] << ',' << values[1] << " fval=" << initial->Fval() << '\n';
#endif

   MnUserParameterState atLimit;
   atLimit.Add("x", 0., 0.1);
   atLimit.Add("y", 0., 0.1);
   atLimit.SetLimits("y", 0., 1.);
   Function afterLimits(Function::Bowl);
   MnMigrad(afterLimits, atLimit)();
   std::cout << "setlimits requested=" << atLimit.Value(1)
             << " state_int2ext=" << atLimit.Int2ext(1, atLimit.IntParameters()[1])
             << " first=" << afterLimits.fFirst[1] << '\n';

   MnUserParameterState oneSided;
   oneSided.Add("x", 0., 0.1);
   oneSided.Add("y", 0., 0.1);
   oneSided.SetLowerLimit("y", 0.);
   oneSided.SetValue("y", 0.);
   Function atOneSidedLimit(Function::Bowl);
   MnMigrad(atOneSidedLimit, oneSided)();
   std::cout << "one-sided exact requested=" << oneSided.Value(1)
             << " state_int2ext=" << oneSided.Int2ext(1, oneSided.IntParameters()[1])
             << " first=" << atOneSidedLimit.fFirst[1] << '\n';

   MnUserParameterState exact;
   exact.Add("x", 0., 0.1);
   exact.Add("y", 0., 0.1, 0., 1.);
   Function exactLimit(Function::Bowl);
   MnMigrad(exactLimit, exact)();
   std::cout << "two-sided exact requested=" << exact.Value(1)
             << " state_int2ext=" << exact.Int2ext(1, exact.IntParameters()[1]) << " first=" << exactLimit.fFirst[1]
             << '\n';

   MnUserParameterState fixed;
   fixed.Add("x", 0.1);
   fixed.Add("y", 0.2);
   Function allFixed(Function::Bowl);
   MnMigrad migrad(allFixed, fixed);
   const auto fixedMinimum = migrad();
   std::cout << "fixed MIGRAD reported=" << fixedMinimum.NFcn() << " application=" << migrad.NumOfCalls()
             << " evaluated=" << allFixed.fCalls << '\n';
}

void Contour()
{
   for (auto shape : {Function::Bowl, Function::BoundedX, Function::CoupledBowl}) {
      Function fcn(shape);
      MnUserParameterState state;
      if (shape == Function::Bowl) {
         state.Add("x", 0., 0.1, -0.2, 0.2);
         state.Add("y", 0., 0.1, -0.2, 0.2);
      } else if (shape == Function::CoupledBowl) {
         state.Add("x", 0., 0.1, -0.8, 0.8);
         state.Add("y", 0., 0.1, -0.5, 0.5);
      } else {
         state.Add("x", 0., 0.1);
         state.Add("y", 0., 0.1);
      }
      const auto min = MnMigrad(fcn, state)();
      const auto before = fcn.fCalls;
      const auto result = MnContours(fcn, min).Contour(0, 1, 16);
      std::cout << "contour shape=" << shape << " returned=" << result().size() << " requested=16"
                << " xvalid=" << result.XMinosError().IsValid() << " yvalid=" << result.YMinosError().IsValid()
                << " y_min_error_parameter=" << result.YMinosError().Parameter() << " reported=" << result.NFcn()
                << " evaluated=" << fcn.fCalls - before;
#ifdef CHECK_CONTOUR_STATUS
      std::cout << " status=" << static_cast<int>(result.GetStatus());
#endif
      std::cout << '\n';
      if (shape == Function::BoundedX) {
         const auto error = MnMinos(fcn, min).Upval(0);
         std::cout << "minos flat profile: valid=" << error.IsValid() << " limit=" << error.AtLimit()
                   << " call_limit=" << error.AtMaxFcn() << " new_min=" << error.NewMinimum()
                   << " nfcn=" << error.NFcn() << " last_state_fval=" << error.State().Fval() << '\n';
      }
   }

   Function simple(Function::Bowl);
   MnUserParameterState state;
   state.Add("x", 0., 0.1, -0.5, 0.5);
   state.Add("y", 0., 0.1);
   const auto min = MnMigrad(simple, state)();
   const auto result = MnContours(simple, min).Contour(0, 1, 4);
   std::cout << "contour x cut: requested=4 returned=" << result().size();
#ifdef CHECK_CONTOUR_STATUS
   std::cout << " status=" << static_cast<int>(result.GetStatus());
#endif
   std::cout << '\n';

   Function scaled(Function::Bowl);
   MnUserParameterState unbounded;
   unbounded.Add("x", 0., 0.1);
   unbounded.Add("y", 0., 0.1);
   const auto unboundedMin = MnMigrad(scaled, unbounded)();
   scaled.fUp = 2.3;
   const auto changedLevel = MnContours(scaled, unboundedMin).Contour(0, 1, 16);
   std::cout << "changed Up: points=" << changedLevel().size() << " fit_Up=" << unboundedMin.Up()
             << " contour_Up=" << scaled.Up() << '\n';
}

void Matrix()
{
   MnAlgebraicSymMatrix hessian(2);
   hessian(0, 0) = -2.;
   hessian(0, 1) = 0.;
   hessian(1, 1) = 2.;
   const auto corrected = MnPosDef{}(MinimumError(hessian, 0.), MnMachinePrecision{});
   std::cout << "matrix input_diagonal=" << hessian(0, 0) << ',' << hessian(1, 1)
             << " output_diagonal=" << corrected.InvHessian()(0, 0) << ',' << corrected.InvHessian()(1, 1)
             << " made_pos_def=" << corrected.IsMadePosDef() << " accurate=" << corrected.IsAccurate() << '\n';

   Function saddle(Function::Saddle);
   MnUserParameterState state;
   state.Add("x", 0., 0.1);
   state.Add("y", 0., 0.1);
   const auto result = MnHesse{}(saddle, state);
   std::cout << "saddle HESSE covariance=" << result.HasCovariance()
             << " cov_status=" << result.CovarianceStatus()
             << " diagonal=" << result.Covariance()(0, 0) << ',' << result.Covariance()(1, 1) << '\n';
}

void HesseCalls()
{
   struct AnalyticBowl : FCNBase {
      double Up() const override { return 1.; }
      bool HasGradient() const override { return true; }
      bool HasHessian() const override { return true; }
      double operator()(const std::vector<double> &p) const override
      {
         ++fEvaluations;
         return p[0] * p[0];
      }
      std::vector<double> Gradient(const std::vector<double> &p) const override { return {2. * p[0]}; }
      std::vector<double> Hessian(const std::vector<double> &) const override
      {
         ++fHessianCalls;
         return {2.};
      }
      mutable unsigned int fEvaluations = 0;
      mutable unsigned int fHessianCalls = 0;
   } fcn;
   MnUserParameterState state;
   state.Add("x", 0., 0.1);
   const auto result = MnHesse{}(fcn, state);
   std::cout << "analytic state HESSE covariance=" << result.HasCovariance()
             << " recorded=" << result.NFcn() << " evaluated=" << fcn.fEvaluations
             << " analytic_hessian=" << fcn.fHessianCalls << '\n';
}

void Generic()
{
   unsigned int evaluations = 0;
   const ROOT::Math::Functor function(
      [&](const double *p) {
         ++evaluations;
         const auto d = p[0] - 0.2;
         return d * d;
      },
      1);
   Minuit2Minimizer minimizer;
   minimizer.SetFunction(function);
   minimizer.SetLowerLimitedVariable(0, "x", 0.4, 0.1, 0.);
   const bool valid = minimizer.Minimize();
   std::cout << "generic MIGRAD valid=" << valid << " status=" << minimizer.Status()
             << " recorded=" << minimizer.NCalls() << " evaluated=" << evaluations << '\n';
   for (int i = 0; i < 2; ++i) {
      const auto before = evaluations;
      double low, high;
      const bool minos = minimizer.GetMinosError(0, low, high);
      std::cout << "generic MINOS valid=" << minos << " status=" << minimizer.Status()
                << " minos_status=" << minimizer.MinosStatus() << " recorded=" << minimizer.NCalls()
                << " evaluated=" << evaluations - before << " low=" << low << " high=" << high << '\n';
   }

   bool flat = false;
   const ROOT::Math::Functor flatFunction([&](const double *p) { return flat ? 0. : p[0] * p[0]; }, 1);
   Minuit2Minimizer flatMinimizer;
   flatMinimizer.SetFunction(flatFunction);
   flatMinimizer.SetVariable(0, "x", 0., 0.1);
   const bool beforeFlat = flatMinimizer.Minimize();
   flat = true;
   const bool flatHesse = flatMinimizer.Hesse();
   std::cout << "generic HESSE after flat callback: MIGRAD valid=" << beforeFlat << " HESSE valid=" << flatHesse
             << " status=" << flatMinimizer.Status() << " cov_status=" << flatMinimizer.CovMatrixStatus()
             << '\n';
}

} // namespace

int main(int argc, char **argv)
{
   if (argc != 2)
      return 2;
   MnPrint::SetGlobalLevel(std::stoi(argv[1]));
   std::cout << std::setprecision(17);
   Start();
   Contour();
   Matrix();
   HesseCalls();
   Generic();
}
