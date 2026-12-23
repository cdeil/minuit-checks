// The macros from the review of ROOT #24774, as one program for the standalone build.
#include "Math/Functor.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMachinePrecision.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnUserParameterState.h"
#include <cstdio>
#include <vector>

struct Fcn : ROOT::Minuit2::FCNBase {
   double operator()(const std::vector<double> &p) const override
   {
      return (p[0] - 1) * (p[0] - 1) + (p[1] - 2) * (p[1] - 2);
   }
   double Up() const override { return 1.; }
};

int main()
{
   using namespace ROOT::Minuit2;
   {
      int calls = 0;
      auto fcn = [&](const double *p) {
         ++calls;
         return (p[0] - 1) * (p[0] - 1) + 10 * (p[1] + 2) * (p[1] + 2) + 0.1 * p[0] * p[0] * p[0] * p[0];
      };
      ROOT::Math::Functor f(fcn, 2);
      Minuit2Minimizer m("Migrad");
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
   {
      // wrong on master already: the precision of a scan stays for the next fit
      ROOT::Math::Functor f([](const double *p) { return p[0] * p[0] + p[1] * p[1]; }, 2);
      Minuit2Minimizer m("Migrad");
      m.SetFunction(f);
      m.SetVariable(0, "x", 1., 0.1);
      m.SetVariable(1, "y", 1., 0.1);
      m.SetPrintLevel(-1);
      m.SetPrecision(1e-7);
      unsigned int n = 5;
      double x[5], y[5];
      m.Scan(0, n, x, y, -1., 1.);
      m.SetPrecision(-1);
      m.Minimize();
      std::printf("Minimize() after a scan with a precision: precision %g\n", m.State().Precision().Eps());
   }
   {
      Fcn fcn;
      MnUserParameterState state;
      state.Add("x", 0.5, 0.1);
      state.Add("y", 0.5, 0.1, 0., 1.); // the minimum is at y = 2, outside the limits
      state.SetPrecision(1e-7);
      MnMigrad migrad(fcn, state);
      FunctionMinimum min = migrad();
      MnUserParameterState hesse = MnHesse{}(fcn, min.UserState());
      std::printf("fit:                y = %.6f  fval = %.6f  precision %g\n", min.UserState().Value("y"), min.Fval(), min.UserState().Precision().Eps());
      std::printf("HESSE on its state: y = %.6f  fval = %.6f  precision %g\n", hesse.Value("y"), hesse.Fval(), hesse.Precision().Eps());
   }
}
