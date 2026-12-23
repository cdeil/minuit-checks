// What users of Minuit2Minimizer see: a fit that did not converge, then Hesse(), then MINOS and a contour.
#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"
#include <cmath>
#include <cstdio>

int main()
{
   auto rosenbrock = [](const double *p) {
      const double a = p[1] - p[0] * p[0];
      const double b = 1. - p[0];
      return 100. * a * a + b * b;
   };
   // with small steps, so that the EDM stays above the goal
   auto noisy = [](const double *p) {
      return (p[0] - 1) * (p[0] - 1) + (p[1] - 2) * (p[1] - 2) + 1e-5 * std::floor(1e6 * p[0]) * 1e-1;
   };
   struct Case {
      const char *name;
      bool noisy;
      double tolerance;
      int maxCalls, maxCallsForHesse;
   };
   for (Case c : {Case{"MIGRAD converges", false, 0.01, 0, 0}, Case{"MIGRAD at the call limit, Hesse() with the same limit", false, 0.01, 30, 30},
                  Case{"MIGRAD at the call limit, Hesse() with a higher limit", false, 0.01, 30, 100000},
                  Case{"MIGRAD above the maximum EDM", true, 1e-4, 0, 0}}) {
      ROOT::Math::Functor f1(rosenbrock, 2), f2(noisy, 2);
      ROOT::Minuit2::Minuit2Minimizer m("Migrad");
      m.SetFunction(c.noisy ? f2 : f1);
      m.SetPrintLevel(-1);
      m.SetTolerance(c.tolerance);
      if (c.maxCalls)
         m.SetMaxFunctionCalls(c.maxCalls);
      m.SetVariable(0, "x", -1.2, 0.1);
      m.SetVariable(1, "y", 1., 0.1);
      const bool fit = m.Minimize();
      const int fitStatus = m.Status();
      if (c.maxCallsForHesse)
         m.SetMaxFunctionCalls(c.maxCallsForHesse);
      const bool hesse = m.Hesse();
      const int hesseStatus = m.Status();
      double lo = 0, hi = 0;
      const bool minos = m.GetMinosError(0, lo, hi);
      unsigned int n = 8;
      double cx[8], cy[8];
      const bool contour = m.Contour(0, 1, n, cx, cy);
      std::printf("%-55s Minimize %d status %d | Hesse %d status %d covStatus %d | MINOS %d | contour %d\n", c.name, (int)fit, fitStatus,
                  (int)hesse, hesseStatus, m.CovMatrixStatus(), (int)minos, (int)contour);
   }
}
