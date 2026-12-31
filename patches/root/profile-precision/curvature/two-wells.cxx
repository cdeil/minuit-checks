// Two nuisance branches with exact global profile crossings at x = -2 and 2.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <cmath>
#include <cstdio>
#include <vector>

using namespace ROOT::Minuit2;

struct Wells final : FCNBase {
   bool single = true;
   mutable unsigned calls = 0;
   double Up() const override { return 1.; }

   template <class T>
   T Eval(T x, T y) const
   {
      const T xx = x * x;
      const T u = y - (x + xx) / (4 * (1 + xx));
      const T d = u * u - 1;
      const T weight = T(0.5) + u / (1 + u * u);
      return 4096 + xx + 1024 * d * d + (T(0.25) - T(0.8125) * xx) * weight;
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return single ? Eval<float>(p[0], p[1]) : Eval<double>(p[0], p[1]);
   }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   for (bool single : {true, false}) {
      Wells fcn;
      fcn.single = single;
      MnUserParameterState state;
      state.Add("x", 0.01, 0.125);
      state.Add("y", -1., 0.125);
      if (single)
         state.SetPrecision(1.e-7);
      const auto fit = MnMigrad(fcn, state, MnStrategy{2})();
      if (!fit.IsValid())
         return 1;
      const double x = fit.UserState().Value(0);
      const unsigned before = fcn.calls;
      const auto e = MnMinos(fcn, fit, 2).Minos(0);
      std::printf("%s x=%.12g lower=%d %.12g upper=%d %.12g parent_calls=%u minos_calls=%u reported=%u\n",
                  single ? "float" : "double", x, int(e.LowerValid()), x + e.Lower(), int(e.UpperValid()),
                  x + e.Upper(), before, fcn.calls - before, e.NFcn());
   }
}
