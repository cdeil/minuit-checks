// Two wells followed by a drop without a lower bound. The second discovery is
// on that drop, so a further unrestricted fit cannot converge.
#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"

#include <cmath>
#include <cstdio>

int main()
{
   // Wells near 0 and 1. Beyond 1.5 the function falls linearly.
   auto loss = [](const double *p) {
      const double x = p[0], t = 0.02;
      const double a = 2 * x * x, b = 2 * (x - 1) * (x - 1) - 0.1, c = 1 - 10 * (x - 1.5);
      return -t * std::log(std::exp(-a / t) + std::exp(-b / t) + std::exp(-c / t));
   };
   int ok = 0;
   for (double up : {1.4, 1.6, 1.8, 2.}) {
      ROOT::Math::Functor f(loss, 1);
      ROOT::Minuit2::Minuit2Minimizer fit(ROOT::Minuit2::kMigrad);
      fit.SetFunction(f);
      fit.SetPrintLevel(-1);
      fit.SetErrorDef(up);
      fit.SetTolerance(0.01);
      fit.SetVariable(0, "x", 0.01, 0.01);
      if (!fit.Minimize())
         return 2;
      double lo, hi;
      ok = fit.GetMinosError(0, lo, hi);
      std::printf("up=%g ok=%d status=%d MinosStatus=%d x=%.6g MinValue=%.6g F(x)=%.6g NFree=%u", up, ok, fit.Status(),
                  fit.MinosStatus(), fit.X()[0], fit.MinValue(), loss(fit.X()), fit.NFree());
      ok = fit.GetMinosError(0, lo, hi);
      std::printf(" | again ok=%d status=%d\n", ok, fit.Status());
   }
}
