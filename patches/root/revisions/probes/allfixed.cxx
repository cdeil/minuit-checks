// Everything a caller of Minuit2Minimizer can read after a fit without free parameters.
#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"
#include <cstdio>

int main()
{
   int ncalls = 0;
   auto fcn = [&](const double *p) {
      ++ncalls;
      return (p[0] - 2.5) * (p[0] - 2.5) + (p[1] + 1.) * (p[1] + 1.) + 3.;
   };
   ROOT::Math::Functor f(fcn, 2);
   for (const char *algo : {"Migrad", "Simplex", "Minimize", "Scan"}) {
      for (int strategy : {0, 1, 2}) {
         for (int validError : {0, 1}) {
            for (int minimize : {0, 1}) {
               ROOT::Minuit2::Minuit2Minimizer m(algo);
               m.SetFunction(f);
               m.SetPrintLevel(-1);
               m.SetStrategy(strategy);
               m.SetValidError(validError);
               m.SetFixedVariable(0, "x", 1.);
               m.SetLimitedVariable(1, "y", 0.5, 0.1, 0., 1.);
               m.FixVariable(1);
               std::printf("%-8s strategy %d validError %d:", algo, strategy, validError);
               if (minimize) {
                  const bool ok = m.Minimize();
                  std::printf(" Minimize %d status %d covStatus %d edm %g fval %g |", (int)ok, m.Status(), m.CovMatrixStatus(), m.Edm(), m.MinValue());
               }
               ncalls = 0;
               const bool ok = m.Hesse();
               const int hesseCalls = ncalls;
               double h[4] = {-1, -1, -1, -1}, c[4] = {-1, -1, -1, -1};
               const bool gh = m.GetHessianMatrix(h);
               const bool gc = m.GetCovMatrix(c);
               std::printf(" Hesse %d calls %d status %d covStatus %d edm %g fval %g hessian %d (%g %g %g %g) cov %d (%g %g %g %g) errors (%g %g)\n", (int)ok, hesseCalls,
                           m.Status(), m.CovMatrixStatus(), m.Edm(), m.MinValue(), (int)gh, h[0], h[1], h[2], h[3], (int)gc, c[0], c[1], c[2], c[3],
                           m.Errors()[0], m.Errors()[1]);
            }
         }
      }
   }
}
