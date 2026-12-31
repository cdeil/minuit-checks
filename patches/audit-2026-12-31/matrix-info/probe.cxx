#include <Minuit2/AnalyticalGradientCalculator.h>
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnFcn.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPosDef.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/VariableMetricBuilder.h>

#include <cmath>
#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

class Quadratic : public FCNBase {
public:
   double operator()(const std::vector<double> &p) const override
   {
      return fOffset + fXCurvature * p[0] * p[0] + fYCurvature * p[1] * p[1] + 2. * fMixed * p[0] * p[1];
   }
   double Up() const override { return 1.; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      return {2. * fXCurvature * p[0] + 2. * fMixed * p[1], 2. * fYCurvature * p[1] + 2. * fMixed * p[0]};
   }
   std::vector<double> Hessian(const std::vector<double> &) const override
   {
      return {2. * fXCurvature, 2. * fMixed, 2. * fMixed, 2. * fYCurvature};
   }
   bool HasGradient() const override { return fAnalytical; }
   bool HasHessian() const override { return fAnalytical; }

   bool fAnalytical = true;
   double fXCurvature = 1.;
   double fYCurvature = 1.;
   double fMixed = 0.;
   double fOffset = 0.;
};

void Show(const char *label, const MinimumError &error)
{
   const auto &v = error.InvHessian();
   std::cout << label << " status=" << error.GetStatus() << " dcovar=" << error.Dcovar()
             << " inverse=[" << v(0, 0) << ',' << v(0, 1) << ',' << v(1, 1) << "]\n";
#ifdef MINUIT2_POSDEF_CORRECTION
   std::cerr << label;
   if (const auto *c = error.GetPosDefCorrection()) {
      std::cerr << " space="
                << (c->fSpace == MinimumError::PosDefCorrection::Space::Hessian ? "Hessian" : "inverse-Hessian")
                << " shift=" << c->fDiagonalShift << " scaling-addition=" << c->fRelativeDiagonalShift;
      if (c->fMinScaledEigenvalue)
         std::cerr << " input-scaled-min-eigenvalue=" << *c->fMinScaledEigenvalue;
      for (const auto &[index, input] : c->fDiagonalReplacements)
         std::cerr << " replacement=[" << index << ',' << input << ']';
   } else {
      std::cerr << " no correction";
   }
   std::cerr << '\n';
#endif
}

void RunWithSuppliedSeed(double offset, VariableMetricBuilder::ErrorUpdatorType update)
{
   // The lower-level builder accepts a supplied state even when its initial Newton direction is uphill.
   Quadratic fcn;
   fcn.fOffset = offset;
   MnUserParameters parameters;
   parameters.Add("x", 1., 0.1);
   parameters.Add("y", -1., 0.1);
   const MnFcn mfcn(fcn, parameters.Trafo());
   const AnalyticalGradientCalculator gc(fcn, parameters.Trafo());
   const MnAlgebraicVector x(parameters.Params());
   const MinimumParameters p(x, MnFcnCaller{mfcn}(x));
   const FunctionGradient g = gc(p);

   MnAlgebraicSymMatrix inverse(2);
   inverse(0, 0) = inverse(1, 1) = 1.;
   inverse(0, 1) = 2.;
   const MinimumError error(inverse, 0.);
   const double edm = VariableMetricEDMEstimator().Estimate(g, error);
   const MinimumState state(p, error, g, edm, mfcn.NumOfCalls());
   const MinimumSeed seed(state, parameters.Trafo());
   std::vector<MinimumState> states{state};
   VariableMetricBuilder builder(update);
   builder.SetPrintLevel(1);
   const auto minimum = builder.Minimum(mfcn, gc, seed, states, 100, 1.e-6);
   // A huge offset makes line-search differences invisible in double precision.
   // The repaired input survives that early exit. With visible differences the updater builds a fresh matrix.
   const char *label = offset ? "MIGRAD retained" : update == VariableMetricBuilder::kBFGS ? "BFGS updated"
                                                                                         : "Davidon updated";
   Show(label, minimum.Error());
}

int main()
{
   std::cout << std::setprecision(17);
   std::cerr << std::setprecision(17);
   MnPrint::SetGlobalLevel(1);
   for (bool analytical : {true, false}) {
      Quadratic fcn;
      fcn.fAnalytical = analytical;
      fcn.fMixed = 2.;
      MnUserCovariance cov(2);
      cov(0, 0) = cov(1, 1) = 2.;
      auto min = MnMigrad(fcn, MnUserParameterState(std::vector<double>{0., 0.}, cov), MnStrategy(0))();
      MnHesse(0)(fcn, min);
      Show(analytical ? "analytical HESSE" : "numerical HESSE", min.Error());
      MnHesse(3)(fcn, min);
      Show(analytical ? "analytical force disabled" : "numerical force disabled", min.Error());
      fcn.fMixed = 0.;
      fcn.fXCurvature = -1.;
      MnHesse(0)(fcn, min);
      Show("diagonal-only HESSE", min.Error());
      MnHesse(3)(fcn, min);
      Show("diagonal-only HESSE with forcing disabled", min.Error());
      if (analytical) {
         // The same final MinimumError matrix can come from a different shift.
         fcn.fXCurvature = -1.5;
         fcn.fYCurvature = 0.5;
         MnHesse(0)(fcn, min);
         Show("same HESSE error with a different shift", min.Error());
      }
   }
   // The Hessian is taken in internal units. At the center of [-2, 2], dx/du = 2.
   Quadratic bounded;
   bounded.fXCurvature = -1.;
   MnUserParameters parameters;
   parameters.Add("x", 0., 0.1, -2., 2.);
   parameters.Add("y", 0., 0.1);
   MnUserCovariance cov(2);
   cov(0, 0) = cov(1, 1) = 2.;
   auto min = MnMigrad(bounded, MnUserParameterState(parameters, cov), MnStrategy(0))();
   MnHesse(0)(bounded, min);
   Show("bounded analytical HESSE", min.Error());

   RunWithSuppliedSeed(1.e20, VariableMetricBuilder::kDavidon);
   RunWithSuppliedSeed(0., VariableMetricBuilder::kDavidon);
   RunWithSuppliedSeed(0., VariableMetricBuilder::kBFGS);

   MnAlgebraicSymMatrix extreme(2);
   extreme(0, 0) = -2.e16;
   extreme(1, 1) = 2.;
   Show("cancellation", MnPosDef()(MinimumError(extreme, 0.25), MnMachinePrecision()));
}
