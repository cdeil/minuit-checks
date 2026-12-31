// Two pairs of patches that merge without a textual conflict or with a trivial one, but do not work together.
// combined.cxx prints the calls of a second fit at strategy 2 and the EDM goal after a stop at the call limit.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <limits>
using namespace ROOT::Minuit2;

struct Valley : FCNBase {
   mutable int calls = 0;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      double f = 0.;
      for (std::size_t i = 0; i < p.size(); ++i)
         f += p[i] * p[i] + (i ? 1.8 * p[i] * p[i - 1] * 0.5 : 0.);
      return f;
   }
};

// The gradient is NaN next to the start, as in the example of migrad-endless-loop.
struct NaNGradient : FCNBase {
   double Up() const override { return 1.; }
   bool HasGradient() const override { return true; }
   bool HasG2() const override { return true; }
   bool HasHessian() const override { return true; }
   double operator()(const std::vector<double> &x) const override { return (x[0] - 1.) * (x[0] - 1.); }
   std::vector<double> Gradient(const std::vector<double> &x) const override
   {
      return {x[0] > 0.4 ? std::numeric_limits<double>::quiet_NaN() : 2. * (x[0] - 1.)};
   }
   std::vector<double> G2(const std::vector<double> &) const override { return {2.}; }
   std::vector<double> Hessian(const std::vector<double> &) const override { return {2.}; }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   for (int n : {2, 5, 10}) {
      Valley f;
      MnUserParameterState st;
      for (int i = 0; i < n; ++i)
         st.Add("p" + std::to_string(i), 1., 0.1);
      const auto a = MnMigrad(f, st, MnStrategy(0))();
      f.calls = 0;
      const auto b = MnMigrad(f, a.UserState(), MnStrategy(2))();
      std::printf("%d parameters: covariance status %d, second fit at strategy 2: %d calls, valid %d\n", n,
                  a.UserState().CovarianceStatus(), f.calls, b.IsValid());
   }
#ifdef GOAL
   MnUserParameterState st;
   st.Add("x", 0., 0.1);
   const auto m = MnMigrad(NaNGradient{}, st, MnStrategy(2))(100);
   std::printf("call limit %d, EDM goal %g\n", m.HasReachedCallLimit(), m.EdmGoal());
#endif
}
