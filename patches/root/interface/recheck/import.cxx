// Import a minimum with known coordinates. No optimizer should move it during conversion.
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnUserParameterState.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <stdexcept>

using namespace ROOT::Minuit2;

namespace {
void PrintConversion(int limits)
{
   int rejected = 0, accepted = 0, large = 0, collapsed = 0;
   double worst = 0.;
   for (int exponent = 1; exponent <= 300; ++exponent) {
      const double x = std::pow(10., -exponent);
      MnUserParameterState p;
      p.Add("x", x, x / 10.);
      if (limits == 1)
         p.SetLowerLimit(0, 0.);
      if (limits == 2)
         p.SetLimits(0, 0., 1.);
      p.SetValue(0, x);
      try {
         const FunctionMinimum m(p, 0., 0., 1.);
         const auto y = m.UserState().Value(0);
         const double distance = std::abs(y - x) / p.Error(0);
         worst = std::max(worst, distance);
         ++accepted;
         large += !(distance <= 1.e-5);
         collapsed += y == 0.;
      } catch (const std::invalid_argument &) {
         ++rejected;
      }
   }
   std::printf("limits=%d accepted=%d rejected=%d moved=%d zero=%d worst_step_fraction=%.8g\n", limits, accepted,
               rejected, large, collapsed, worst);
}

void Check(const char *name, const MnUserParameterState &p, double up = 1.)
{
   try {
      const FunctionMinimum m(p, 0., 0., up);
      std::printf("%s accepted valid=%d reported=%.17g", name, m.IsValid(), m.UserState().Value(0));
      if (m.HasCovariance())
         std::printf(" covariance=%.17g", m.UserCovariance()(0, 0));
      std::puts("");
   } catch (const std::invalid_argument &) {
      std::printf("%s rejected\n", name);
   }
}
} // namespace

int main()
{
   for (int i = 0; i <= 2; ++i)
      PrintConversion(i);
   const double nan = std::numeric_limits<double>::quiet_NaN();
   MnUserParameterState state;
   state.Add("fixed", nan, 0.1);
   state.Fix(0);
   state.Add("x", 0., 1.);
   Check("nonfinite_fixed", state);
   state.SetValue(0, 0.);
   state.SetLimits(0, -1., 1.);
   state.SetValue(0, 5.);
   Check("inconsistent_cache", state);
   MnUserParameterState constant;
   constant.Add("constant", nan);
   constant.Add("x", 0., 1.);
   Check("nonfinite_constant", constant);
   MnUserParameterState fixed;
   fixed.Add("a", 0., 0.1);
   fixed.Add("b", 2., 0.25, 0., 1.);
   fixed.Fix(1);
   Check("fixed_added_outside", fixed);
   fixed.SetValue(1, 1.);
   Check("fixed_at_limit", fixed);
   fixed.SetUpperLimit(1, 0.5);
   Check("fixed_limit_changed", fixed);

   MnUserParameters full;
   full.Add("a", 0., 1.);
   full.Add("b", 0., 1.);
   full.Fix(1);
   MnUserCovariance both(2);
   both(0, 0) = 5.;
   both(0, 1) = 2.;
   both(1, 1) = 4.;
   Check("correlated_fixed", MnUserParameterState(full, both));
   MnUserCovariance reduced(1);
   reduced(0, 0) = 4.; // conditional variance, 5 - 2*2/4
   Check("conditional_free", MnUserParameterState(full, reduced));
   both(0, 1) = 0.;
   Check("independent_fixed", MnUserParameterState(full, both));

   MnUserParameters p;
   p.Add("x", 0., 1.);
   MnUserCovariance cov(1);
   cov(0, 0) = 1.;
   Check("huge_up", MnUserParameterState(p, cov), 1.e308);
   p.SetLimits(0, -1.e-305, 1.e-305);
   Check("tiny_range", MnUserParameterState(p, cov));
}
