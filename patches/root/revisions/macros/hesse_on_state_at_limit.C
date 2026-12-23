#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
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

void hesse_on_state_at_limit()
{
   using namespace ROOT::Minuit2;
   Fcn fcn;
   MnUserParameterState state;
   state.Add("x", 0.5, 0.1);
   state.Add("y", 0.5, 0.1, 0., 1.); // the minimum is at y = 2, outside the limits
   state.SetPrecision(1e-7);

   MnMigrad migrad(fcn, state);
   FunctionMinimum min = migrad();
   MnUserParameterState hesse = MnHesse{}(fcn, min.UserState());
   std::printf("fit:                y = %.6f  fval = %.6f\n", min.UserState().Value("y"), min.Fval());
   std::printf("HESSE on its state: y = %.6f  fval = %.6f\n", hesse.Value("y"), hesse.Fval());
}
