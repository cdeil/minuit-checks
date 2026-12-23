// What a FunctionMinimum says after sequences of MIGRAD and HESSE calls.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinimumState.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

struct Rosenbrock final : FCNBase {
   mutable int fNCalls = 0;
   int fNaNCall = 0; // number of the call that returns NaN, 0 for none
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      if (++fNCalls == fNaNCall)
         return std::numeric_limits<double>::quiet_NaN();
      const double a = p[1] - p[0] * p[0];
      const double b = 1. - p[0];
      return 100. * a * a + b * b;
   }
};

void show(const char *what, const FunctionMinimum &min)
{
   std::printf("   %-34s valid %d  call limit %d  above max EDM %d  EDM %-9.3g accurate covariance %d\n", what, (int)min.IsValid(),
               (int)min.HasReachedCallLimit(), (int)min.IsAboveMaxEdm(), min.Edm(), (int)min.HasAccurateCovar());
}

// HESSE in which the last function call returns NaN
void nanHesse(FunctionMinimum &min)
{
   Rosenbrock count;
   FunctionMinimum copy(min.Seed(), min.States(), min.Up());
   MnHesse{}(count, copy);
   Rosenbrock bad;
   bad.fNaNCall = count.fNCalls;
   MnHesse{}(bad, min);
}

int main()
{
   MnPrint::SetGlobalLevel(-1);
   Rosenbrock fcn;
   MnUserParameterState state;
   state.Add("x", -1.2, 0.1);
   state.Add("y", 1., 0.1);
   const FunctionMinimum converged = MnMigrad(fcn, state)();
   const auto copy = [](const FunctionMinimum &m, FunctionMinimum::Status s = FunctionMinimum::MnValid) {
      return FunctionMinimum(m.Seed(), m.States(), m.Up(), s);
   };

   std::printf("T1 MIGRAD stops at the call limit\n");
   FunctionMinimum t1 = MnMigrad(fcn, state)(30);
   show("after MIGRAD", t1);
   MnHesse{}(fcn, t1);
   show("after HESSE", t1);
   MnHesse{}(fcn, t1);
   show("after a second HESSE", t1);

   std::printf("T2 MIGRAD converges\n");
   FunctionMinimum t2 = copy(converged);
   MnHesse{}(fcn, t2);
   show("after HESSE", t2);

   std::printf("T3 MIGRAD ends above the maximum EDM\n");
   FunctionMinimum t3 = copy(converged, FunctionMinimum::MnAboveMaxEdm);
   MnHesse{}(fcn, t3);
   show("after HESSE", t3);

   std::printf("T4 MIGRAD converges, HESSE runs out of calls\n");
   FunctionMinimum t4 = copy(converged);
   MnHesse{}(fcn, t4, t4.NFcn() + 3);
   show("after the HESSE that ran out", t4);
   MnHesse{}(fcn, t4, 100000);
   show("after a HESSE with enough calls", t4);

   std::printf("T5 MIGRAD converges, HESSE gets an EDM of NaN\n");
   FunctionMinimum t5 = copy(converged);
   nanHesse(t5);
   show("after the HESSE with NaN", t5);
   MnHesse{}(fcn, t5);
   show("after a HESSE without NaN", t5);

   std::printf("T6 MIGRAD ends above the maximum EDM, HESSE gets an EDM of NaN\n");
   FunctionMinimum t6 = copy(converged, FunctionMinimum::MnAboveMaxEdm);
   nanHesse(t6);
   show("after the HESSE with NaN", t6);
   MnHesse{}(fcn, t6);
   show("after a HESSE without NaN", t6);

   std::printf("T7 MIGRAD ends with an EDM of NaN\n");
   std::vector<MinimumState> states = converged.States();
   const MinimumState last = states.back();
   states.back() = MinimumState(last.Parameters(), last.Error(), last.Gradient(), std::numeric_limits<double>::quiet_NaN(), last.NFcn());
   FunctionMinimum t7(converged.Seed(), states, converged.Up());
   show("after MIGRAD", t7);
   MnHesse{}(fcn, t7);
   show("after HESSE", t7);

   std::printf("T8 MIGRAD stops at the call limit, HESSE runs out of calls\n");
   FunctionMinimum t8 = MnMigrad(fcn, state)(30);
   MnHesse{}(fcn, t8, t8.NFcn() + 3);
   show("after the HESSE that ran out", t8);
   MnHesse{}(fcn, t8, 100000);
   show("after a HESSE with enough calls", t8);
}
