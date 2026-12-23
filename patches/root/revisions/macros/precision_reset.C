#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnMachinePrecision.h"
#include "Minuit2/MnUserParameterState.h"
#include <cstdio>

void precision_reset()
{
   int calls = 0;
   auto fcn = [&](const double *p) {
      ++calls;
      return (p[0] - 1) * (p[0] - 1) + 10 * (p[1] + 2) * (p[1] + 2) + 0.1 * p[0] * p[0] * p[0] * p[0];
   };
   ROOT::Math::Functor f(fcn, 2);
   ROOT::Minuit2::Minuit2Minimizer m("Migrad");
   m.SetFunction(f);
   m.SetVariable(0, "x", 0., 0.1);
   m.SetVariable(1, "y", 0., 0.1);
   m.SetPrintLevel(-1);

   m.SetPrecision(1e-7);
   m.Minimize();
   m.SetPrecision(-1); // <= 0: "left to the minimizer", the default
   calls = 0;
   m.Minimize();
   std::printf("second Minimize(): precision %g, %d calls\n", m.State().Precision().Eps(), calls);
}
