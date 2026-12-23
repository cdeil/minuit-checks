// The macro from the review of ROOT #24773, as a program for the standalone build.
#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"
#include <cstdio>
#include <limits>

int main()
{
   auto fcn = [](const double *p) { return (p[0] - 2.5) * (p[0] - 2.5) + (p[1] + 1.) * (p[1] + 1.); };
   ROOT::Math::Functor f(fcn, 2);
   const double nan = std::numeric_limits<double>::quiet_NaN();
   for (int kind : {0, 1, 2}) {
      ROOT::Minuit2::Minuit2Minimizer m("Migrad");
      m.SetFunction(f);
      m.SetPrintLevel(-1);
      if (kind == 0)
         m.SetLimitedVariable(0, "x", nan, 0.1, 0., 4.);
      else if (kind == 1)
         m.SetUpperLimitedVariable(0, "x", nan, 0.1, 4.);
      else
         m.SetLowerLimitedVariable(0, "x", nan, 0.1, 0.);
      m.SetVariable(1, "y", 0., 0.1);
      const bool ok = m.Minimize();
      std::printf("%s: Minimize() returns %d, status %d, x = %.3f\n",
                  kind == 0 ? "limits [0, 4]" : kind == 1 ? "upper limit 4" : "lower limit 0", (int)ok, m.Status(), m.X()[0]);
   }
   // the case of the pull request: a fit that ended at 2.5 in [0, 4], then wider limits
   ROOT::Minuit2::Minuit2Minimizer m("Migrad");
   m.SetFunction(f);
   m.SetPrintLevel(-1);
   m.SetLimitedVariable(0, "x", 1., 0.1, 0., 4.);
   m.SetVariable(1, "y", 0., 0.1);
   m.Minimize();
   m.SetVariableLimits(0, -10., 10.);
   std::printf("after widening the limits the next fit starts at x = %.4f\n",
               m.State().Int2ext(0, m.State().IntParameters()[0]));
}
