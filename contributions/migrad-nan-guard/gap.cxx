#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <limits>
using namespace ROOT::Minuit2;
struct Gap : FCNBase {
   double outside;
   mutable int calls = 0, nanpar = 0;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls; nanpar += std::isnan(p[0]);
      const double x = p[0];
      if (x <= 0. && x > -20.) return outside;
      return std::sqrt(1. + (x - 1.) * (x - 1.));
   }
};
int main()
{
   MnPrint::SetGlobalLevel(-1);
   for (double out : {std::numeric_limits<double>::quiet_NaN(), std::numeric_limits<double>::infinity(), std::numeric_limits<double>::max()})
      for (unsigned s : {0u, 1u, 2u})
         for (double start : {4., 6., 10.}) {
            Gap f; f.outside = out;
            MnUserParameterState st; st.Add("x", start, 0.1);
            FunctionMinimum m = MnMigrad(f, st, MnStrategy{s})();
            std::printf("outside %g strategy %u start %g: valid %d x %.6g f %.6g calls %d nanpar %d\n", out, s, start, m.IsValid(), m.UserState().Value(0), m.Fval(), f.calls, f.nanpar);
         }
}
