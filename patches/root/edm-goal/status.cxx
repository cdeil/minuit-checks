// What a FunctionMinimum says after HESSE: without the EDM goal, with it, and with the step that iminuit uses
// instead of the overload of MnHesse (update_fmin in its bindings).
// The minimum sits at the start values (1, 1) of f = x^2 + y^2, where the EDM after HESSE is 2.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinimumState.h"
#include "Minuit2/MnFcn.h"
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

struct Paraboloid final : FCNBase {
   mutable int fNCalls = 0;
   int fNaNCall = 0; // number of the call that returns NaN, 0 for none
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      if (++fNCalls == fNaNCall)
         return std::numeric_limits<double>::quiet_NaN();
      return p[0] * p[0] + p[1] * p[1];
   }
};

void iminuitUpdate(const FCNBase &fcn, FunctionMinimum &min, unsigned int maxcalls, double goal)
{
   MnFcn mfcn{fcn, min.UserState().Trafo(), 0};
   MinimumState st = MnHesse{}(mfcn, min.State(), min.UserState().Trafo(), maxcalls);
   const double edm = st.Edm();
   if (edm > 10 * goal)
      min.Add(st, FunctionMinimum::MnAboveMaxEdm);
   else if (st.Error().HasReachedCallLimit())
      min.Add(st, FunctionMinimum::MnReachedCallLimit);
   else if (st.Error().IsAvailable())
      min.Add(st);
}

std::string say(const FunctionMinimum &min)
{
   std::string s = min.IsValid() ? "valid" : "invalid";
   if (min.HasReachedCallLimit())
      s += ", call limit";
   if (min.IsAboveMaxEdm())
      s += ", above max EDM";
   return s;
}

enum Hesse { kWorks, kOutOfCalls, kNaN };

int main()
{
   MnPrint::SetGlobalLevel(-1);
   Paraboloid fcn;
   MnUserParameterState state;
   state.Add("x", 1., 0.1);
   state.Add("y", 1., 0.1);
   const FunctionMinimum atStart = MnMigrad(fcn, state)(1);
   fcn.fNCalls = 0;
   {
      FunctionMinimum count(atStart.Seed(), atStart.States(), atStart.Up());
      MnHesse{}(fcn, count);
   }
   const int nCallsOfHesse = fcn.fNCalls;

   struct Case {
      const char *text;
      FunctionMinimum::Status status;
      double goal;
      std::vector<Hesse> calls;
   };
   const double within = 0.21, above = 0.19; // 10 times the goal is the maximum EDM
   const std::vector<Case> cases = {
      {"MIGRAD valid, EDM after HESSE within the maximum", FunctionMinimum::MnValid, within, {kWorks}},
      {"MIGRAD valid, EDM after HESSE above the maximum", FunctionMinimum::MnValid, above, {kWorks}},
      {"MIGRAD above the maximum EDM, EDM after HESSE within", FunctionMinimum::MnAboveMaxEdm, within, {kWorks}},
      {"MIGRAD above the maximum EDM, EDM after HESSE above", FunctionMinimum::MnAboveMaxEdm, above, {kWorks}},
      {"MIGRAD at the call limit, EDM after HESSE within", FunctionMinimum::MnReachedCallLimit, within, {kWorks}},
      {"MIGRAD at the call limit, EDM after HESSE above", FunctionMinimum::MnReachedCallLimit, above, {kWorks}},
      {"MIGRAD valid, HESSE runs out of calls", FunctionMinimum::MnValid, within, {kOutOfCalls}},
      {"then HESSE works, EDM within", FunctionMinimum::MnValid, within, {kOutOfCalls, kWorks}},
      {"MIGRAD above the maximum EDM, HESSE runs out of calls", FunctionMinimum::MnAboveMaxEdm, within, {kOutOfCalls}},
      {"then HESSE works, EDM within", FunctionMinimum::MnAboveMaxEdm, within, {kOutOfCalls, kWorks}},
      {"MIGRAD above the maximum EDM, HESSE gets an EDM of NaN", FunctionMinimum::MnAboveMaxEdm, within, {kNaN}},
      {"then HESSE works, EDM within", FunctionMinimum::MnAboveMaxEdm, within, {kNaN, kWorks}},
   };
   std::printf("| Sequence | Without the goal | With the goal | iminuit |\n|---|---|---|---|\n");
   for (const Case &c : cases) {
      std::string out[3];
      for (int variant = 0; variant < 3; ++variant) {
         FunctionMinimum min(atStart.Seed(), atStart.States(), atStart.Up(), c.status);
#ifndef NO_GOAL
         if (variant == 1)
            min.SetEdmGoal(c.goal);
#endif
         for (Hesse h : c.calls) {
            Paraboloid f;
            if (h == kNaN)
               f.fNaNCall = nCallsOfHesse;
            // the overload counts the calls of the minimizer, iminuit starts at zero
            if (variant == 2)
               iminuitUpdate(f, min, h == kOutOfCalls ? 3 : 0, c.goal);
            else
               MnHesse{}(f, min, h == kOutOfCalls ? min.NFcn() + 3 : 0);
         }
         out[variant] = say(min);
      }
      const bool differs = out[1] != out[2];
      std::printf("| %s | %s | %s | %s%s%s |\n", c.text, out[0].c_str(), out[1].c_str(), differs ? "**" : "", out[2].c_str(),
                  differs ? "**" : "");
   }
}
