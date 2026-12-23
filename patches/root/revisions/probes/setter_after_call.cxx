// A Minuit2Minimizer that is used again: a value set at or next to a limit after an operation that ran with a
// coarse precision. Prints the precision of the state when the value is set, and where the next fit starts.
#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"
#include <cstdio>

int main()
{
   const char *operations[] = {"Minimize", "Hesse", "GetMinosError", "Contour", "Scan"};
   const char *ways[] = {"SetVariableValue(0.99999)", "SetVariableValue(1)", "SetLimitedVariable(0.99999)",
                         "Fix, SetVariableValue(0.99999), Release"};
   for (double next : {1.e-7, -1.}) {
      for (int op = 0; op < 5; ++op) {
         // The four ways to set the value after Minimize, the first one after the other operations.
         for (int way = 0; way < (op == 0 ? 4 : 1); ++way) {
            int calls = 0;
            double first = 0.;
            ROOT::Math::Functor fcn(
               [&](const double *p) {
                  if (calls++ == 0)
                     first = p[0];
                  return (p[0] - 0.5) * (p[0] - 0.5) + p[1] * p[1];
               },
               2);
            ROOT::Minuit2::Minuit2Minimizer minimizer;
            minimizer.SetPrintLevel(-1);
            minimizer.SetFunction(fcn);
            minimizer.SetLimitedVariable(0, "x", 0.6, 0.1, 0., 1.);
            minimizer.SetVariable(1, "y", 1., 0.1);

            minimizer.SetPrecision(1.e-7);
            minimizer.Minimize();
            unsigned int n = 8;
            double x[8], y[8], low = 0., up = 0.;
            if (op == 1)
               minimizer.Hesse();
            if (op == 2)
               minimizer.GetMinosError(1, low, up);
            if (op == 3)
               minimizer.Contour(0, 1, n, x, y);
            if (op == 4)
               minimizer.Scan(1, n, x, y, -0.5, 0.5);

            minimizer.SetPrecision(next);
            const double before = minimizer.State().Precision().Eps();
            if (way == 0)
               minimizer.SetVariableValue(0, 0.99999);
            if (way == 1)
               minimizer.SetVariableValue(0, 1.);
            if (way == 2)
               minimizer.SetLimitedVariable(0, "x", 0.99999, 0.1, 0., 1.);
            if (way == 3) {
               minimizer.FixVariable(0);
               minimizer.SetVariableValue(0, 0.99999);
               minimizer.ReleaseVariable(0);
            }
            calls = 0;
            minimizer.Minimize();
            std::printf("after %-13s  %-39s  next precision %-5g  state %-8.3g  fit starts at x = %.9f,"
                        " %2d calls, ends at x = %.6f\n",
                        operations[op], ways[way], next, before, first, calls, minimizer.X()[0]);
         }
      }
   }
   return 0;
}
