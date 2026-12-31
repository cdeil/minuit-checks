#include "Minuit2/FCNBase.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnFunctionCross.h"
#include "Minuit2/MnMachinePrecision.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnStrategy.h"

#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

class Quadratic final : public FCNBase {
public:
   enum Derivatives { Numeric, GradientOnly, Diagonal, FullHessian };
   Derivatives derivatives = Numeric;
   mutable unsigned calls = 0;
   mutable unsigned nonfinite = 0;
   mutable unsigned gradients = 0;

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      nonfinite += !std::isfinite(p[0]) || !std::isfinite(p[1]);
      return p[0] * p[0] + p[1] * p[1] + (p.size() > 2 ? p[2] * p[2] : 0.);
   }

   bool HasGradient() const override { return derivatives != Numeric; }
   bool HasG2() const override { return derivatives == Diagonal; }
   bool HasHessian() const override { return derivatives == FullHessian; }

   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      ++gradients;
      return {2. * p[0], 2. * p[1]};
   }

   std::vector<double> G2(const std::vector<double> &) const override { return {2., 2.}; }
   std::vector<double> Hessian(const std::vector<double> &) const override { return {2., 0., 0., 2.}; }
   double Up() const override { return 1.; }
};

enum Limits { Unbounded, LowerLimited, DoubleLimited, Fixed, FixedLimited };

void Run(const char *label, Quadratic::Derivatives derivatives, Limits limits,
         double error, double origin, double direction, double fmin, unsigned maxcalls,
         unsigned strategy = 0, bool limitScan = false, double x = .125)
{
   Quadratic fcn;
   fcn.derivatives = derivatives;
   MnUserParameterState state;
   state.Add("nuisance", .125, .1);
   state.Add("scan", .1, .1);
   if (limitScan)
      state.SetUpperLimit(1, .2);
   state.Fix(1);
   state.SetError(0, error);
   if (limits == LowerLimited)
      state.SetLowerLimit(0, -2.);
   if (limits == DoubleLimited || limits == FixedLimited)
      state.SetLimits(0, -2., 2.);
   if (limits == Fixed || limits == FixedLimited)
      state.Fix(0);
   if (limits == FixedLimited)
      state.Add("free", .1, .1);
   state.SetValue(0, x);
   std::vector<unsigned> scan{1};
   std::vector<double> start{origin};
   std::vector<double> step{direction};
   const auto result = MnFunctionCross(fcn, state, fmin, MnStrategy(strategy))(scan, start, step, .1, maxcalls);
   std::cout << label << " valid=" << result.IsValid() << " limit=" << result.AtLimit()
             << " maxfcn=" << result.AtMaxFcn() << " newmin=" << result.NewMinimum()
             << " count=" << result.NFcn() << "/" << fcn.calls << " nonfinite=" << fcn.nonfinite
             << " gradients=" << fcn.gradients << " fval=" << result.State().Fval()
             << " scan=" << result.State().Value(1) << '\n';
}

int main()
{
   const double nan = std::numeric_limits<double>::quiet_NaN();
   const double inf = std::numeric_limits<double>::infinity();
   const double largest = std::numeric_limits<double>::max();
   using Q = Quadratic;
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   Run("ordinary-numerical", Q::Numeric, Unbounded, .1, .9, .4, 0., 100);
   Run("ordinary-gradient", Q::GradientOnly, Unbounded, .1, .9, .4, 0., 100);
   Run("ordinary-limit", Q::Numeric, DoubleLimited, .1, .9, .4, 0., 100);
   Run("ordinary-parameter-limit", Q::Numeric, DoubleLimited, .1, .2, .4, 0., 100, 0, true);
   Run("inf-step-parameter-limit", Q::Numeric, DoubleLimited, inf, .2, .4, 0., 100, 0, true);
   Run("ordinary-newminimum", Q::Numeric, Unbounded, .1, .1, .4, .5, 100);
   Run("ordinary-calllimit", Q::Numeric, Unbounded, .1, .9, .4, 0., 1);
   Run("nan-fixed-numerical", Q::Numeric, Fixed, nan, .9, .4, 0., 100);
   Run("nan-step-numerical", Q::Numeric, Unbounded, nan, .9, .4, 0., 100);
   Run("nan-step-gradient", Q::GradientOnly, Unbounded, nan, .9, .4, 0., 100);
   Run("nan-step-g2", Q::Diagonal, Unbounded, nan, .9, .4, 0., 100);
   Run("nan-step-g2-strategy3", Q::Diagonal, Unbounded, nan, .9, .4, 0., 100, 3);
   Run("nan-step-hessian", Q::FullHessian, Unbounded, nan, .9, .4, 0., 100);
   Run("nan-step-hessian-strategy3", Q::FullHessian, Unbounded, nan, .9, .4, 0., 100, 3);
   Run("inf-step-limits", Q::Numeric, DoubleLimited, inf, .9, .4, 0., 100);
   Run("inf-step-limits-newminimum", Q::Numeric, DoubleLimited, inf, .1, .4, .5, 100);
   Run("inf-value-limits", Q::Numeric, DoubleLimited, .1, .9, .4, 0., 100, 0, false, inf);
   Run("inf-value-fixed", Q::Numeric, Fixed, .1, .9, .4, 0., 100, 0, false, inf);
   Run("inf-fixed-bound-with-free-nuisance", Q::Numeric, FixedLimited, .1, .9, .4, 0., 100, 0, false, inf);
   Run("largest-step", Q::Numeric, Unbounded, largest, .9, .4, 0., 100);
   Run("largest-step-newminimum", Q::Numeric, Unbounded, largest, .1, .4, .5, 100);
   Run("largest-step-calllimit", Q::Numeric, Unbounded, largest, .9, .4, 0., 1);
   Run("largest-step-onelimit", Q::Numeric, LowerLimited, largest, .9, .4, 0., 100);
   Run("inf-direction-valid-first-hit", Q::Numeric, Fixed, .1, 1., inf, .015625, 100);
}
