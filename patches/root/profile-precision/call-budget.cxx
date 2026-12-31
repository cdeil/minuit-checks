// Count every call, including failed attempts and the two separate MINOS sides.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include <cmath>
#include <cstdio>
#include <vector>

using namespace ROOT::Minuit2;

struct Gaussian : FCNBase {
   mutable unsigned int calls = 0;
   double Up() const override { return 0.5; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const float d = p[0] - 1., s = p[1];
      return 200.f * (std::log(s) + 0.5f * (4.f + d * d) / (s * s));
   }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::puts("strat budget side valid atmax lower_min reported counted endpoint");
   for (unsigned level : {0, 1, 2}) {
      const MnStrategy strategy(level);
      Gaussian fcn;
      MnUserParameterState state;
      state.Add("mean", 1., 0.1);
      state.Add("sigma", 2., 0.1);
      state.SetLowerLimit(1, 0.1);
      state.SetPrecision(1.e-7);
      // Hold the parent fit fixed while varying the strategy of the profile search.
      const auto minimum = MnMigrad(fcn, state, MnStrategy(1))();
      if (!minimum.IsValid())
         return 2;
      const MnMinos minos(fcn, minimum, strategy);
      for (unsigned budget = 1; budget <= 200; ++budget) {
         for (int side : {-1, 1}) {
            const auto before = fcn.calls;
            const auto out = side < 0 ? minos.Loval(0, budget) : minos.Upval(0, budget);
            std::printf("%u %u %d %d %d %d %u %u %.17g\n", level, budget, side, out.IsValid(), out.AtMaxFcn(),
                        out.NewMinimum(), out.NFcn(), fcn.calls - before, out.IsValid() ? out.State().Value(0) : 0.);
         }
      }
   }
}
