#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"
#include <cstdio>
#include <limits>

void nan_start()
{
   auto fcn = [](const double *p) { return (p[0] - 2.5) * (p[0] - 2.5) + (p[1] + 1.) * (p[1] + 1.); };
   ROOT::Math::Functor f(fcn, 2);
   const double nan = std::numeric_limits<double>::quiet_NaN();
   for (bool twoSided : {true, false}) {
      ROOT::Minuit2::Minuit2Minimizer m("Migrad");
      m.SetFunction(f);
      m.SetPrintLevel(-1);
      if (twoSided)
         m.SetLimitedVariable(0, "x", nan, 0.1, 0., 4.);
      else
         m.SetUpperLimitedVariable(0, "x", nan, 0.1, 4.);
      m.SetVariable(1, "y", 0., 0.1);
      const bool ok = m.Minimize();
      std::printf("%s: Minimize() returns %d, status %d, x = %.3f\n", twoSided ? "limits [0, 4]" : "upper limit 4", (int)ok,
                  m.Status(), m.X()[0]);
   }
}
