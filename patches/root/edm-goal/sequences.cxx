// What a FunctionMinimum says after sequences of MIGRAD and HESSE calls, for a minimum without the EDM goal and for
// one with it. Prints one row of a table per state. Used to compare the change with a variant of it in which
// MnHesse reads the status through HasReachedCallLimit() and IsAboveMaxEdm() instead of
// FunctionMinimum::AddKeepingStatus.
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
#include <string>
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

std::string status(const FunctionMinimum &min)
{
   if (min.IsValid())
      return "valid";
   if (min.HasReachedCallLimit())
      return "invalid, call limit";
   if (min.IsAboveMaxEdm())
      return std::isnan(min.Edm()) ? "invalid, EDM is NaN" : "invalid, above max EDM";
   return "invalid";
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

// the states after each sequence, in the order of the rows
std::vector<std::string> run(bool withGoal)
{
   Rosenbrock fcn;
   MnUserParameterState state;
   state.Add("x", -1.2, 0.1);
   state.Add("y", 1., 0.1);
   const FunctionMinimum converged = MnMigrad(fcn, state)();
   const double goal = withGoal ? converged.EdmGoal() : 0.;
   const auto copy = [&](const FunctionMinimum &m, FunctionMinimum::Status s = FunctionMinimum::MnValid) {
      FunctionMinimum c(m.Seed(), m.States(), m.Up(), s);
      c.SetEdmGoal(goal);
      return c;
   };
   const auto atCallLimit = [&]() {
      FunctionMinimum m = MnMigrad(fcn, state)(30);
      m.SetEdmGoal(goal);
      return m;
   };
   std::vector<std::string> rows;

   FunctionMinimum t1 = atCallLimit();
   MnHesse{}(fcn, t1);
   rows.push_back(status(t1));
   MnHesse{}(fcn, t1);
   rows.push_back(status(t1));

   FunctionMinimum t2 = copy(converged);
   MnHesse{}(fcn, t2);
   rows.push_back(status(t2));

   FunctionMinimum t3 = copy(converged, FunctionMinimum::MnAboveMaxEdm);
   MnHesse{}(fcn, t3);
   rows.push_back(status(t3));

   FunctionMinimum t4 = copy(converged);
   MnHesse{}(fcn, t4, t4.NFcn() + 3);
   rows.push_back(status(t4));
   MnHesse{}(fcn, t4, 100000);
   rows.push_back(status(t4));

   FunctionMinimum t5 = copy(converged);
   nanHesse(t5);
   rows.push_back(status(t5));
   MnHesse{}(fcn, t5);
   rows.push_back(status(t5));

   FunctionMinimum t6 = copy(converged, FunctionMinimum::MnAboveMaxEdm);
   nanHesse(t6);
   rows.push_back(status(t6));
   MnHesse{}(fcn, t6);
   rows.push_back(status(t6));

   std::vector<MinimumState> states = converged.States();
   const MinimumState last = states.back();
   states.back() = MinimumState(last.Parameters(), last.Error(), last.Gradient(),
                                std::numeric_limits<double>::quiet_NaN(), last.NFcn());
   FunctionMinimum t7(converged.Seed(), states, converged.Up());
   t7.SetEdmGoal(goal);
   MnHesse{}(fcn, t7);
   rows.push_back(status(t7));

   FunctionMinimum t8 = atCallLimit();
   MnHesse{}(fcn, t8, t8.NFcn() + 3);
   rows.push_back(status(t8));
   MnHesse{}(fcn, t8, 100000);
   rows.push_back(status(t8));

   FunctionMinimum t9 = copy(converged, FunctionMinimum::MnAboveMaxEdm);
   MnHesse{}(fcn, t9, t9.NFcn() + 3);
   rows.push_back(status(t9));
   MnHesse{}(fcn, t9, 100000);
   rows.push_back(status(t9));
   return rows;
}

int main()
{
   MnPrint::SetGlobalLevel(-1);
   const char *labels[] = {
      "MIGRAD at the call limit, HESSE",
      "then HESSE again",
      "MIGRAD converges, HESSE",
      "MIGRAD above the maximum EDM, HESSE",
      "MIGRAD converges, HESSE runs out of calls",
      "then HESSE succeeds",
      "MIGRAD converges, HESSE gets an EDM of NaN",
      "then HESSE succeeds",
      "MIGRAD above the maximum EDM, HESSE gets an EDM of NaN",
      "then HESSE succeeds",
      "MIGRAD ends with an EDM of NaN, HESSE",
      "MIGRAD at the call limit, HESSE runs out of calls",
      "then HESSE succeeds",
      "MIGRAD above the maximum EDM, HESSE runs out of calls",
      "then HESSE succeeds",
   };
   const std::vector<std::string> without = run(false);
   const std::vector<std::string> with = run(true);
   std::printf("| Sequence | Without the goal | With the goal |\n|---|---|---|\n");
   for (std::size_t i = 0; i < without.size(); ++i)
      std::printf("| %s | %s | %s |\n", labels[i], without[i].c_str(), with[i].c_str());
}
