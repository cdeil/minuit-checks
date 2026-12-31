#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinimize.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnSimplex.h"

#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <string_view>

using namespace ROOT::Minuit2;

namespace {

struct Trace {
   enum class Stop { Unseen, EdmGoal, ZeroGradient, Stagnation, CallLimit, NonPositiveDefinite, NaNEdm };
   unsigned passes = 0;
   Stop stop = Stop::Unseen;
   bool passMachineLimit = false;
   bool hesseMachineLimit = false;
   bool finalAboveLimit = false;
   bool simplexReturned = false;
};

Trace trace;

bool StartsWith(std::string_view text, std::string_view prefix)
{
   return text.substr(0, prefix.size()) == prefix;
}

struct CallTrace {
   unsigned count = 0;
   std::uint64_t hash = 14695981039346656037ull;

   void Record(const std::vector<double> &x)
   {
      ++count;
      for (double value : x) {
         std::uint64_t bits;
         std::memcpy(&bits, &value, sizeof bits);
         hash = (hash ^ bits) * 1099511628211ull;
      }
   }
};

class Objective final : public FCNBase {
public:
   double offset = 0.;
   double centerX = 0.;
   double centerY = 0.;
   bool valley = false;
   bool analytic = true;
   bool constant = false;
   bool undefinedGradientAtMinimum = false;
   mutable std::array<CallTrace, 4> calls;

   double Excess(const std::vector<double> &x) const
   {
      if (constant)
         return 0.;
      const double u = x[0] - centerX;
      if (!valley)
         return u * u;
      const double t = x[1] - centerY - u * u;
      return u * u + 10. * t * t;
   }

   double operator()(const std::vector<double> &x) const override
   {
      calls[0].Record(x);
      return offset + Excess(x);
   }

   double Up() const override { return 1.; }
   bool HasGradient() const override { return analytic; }
   bool HasG2() const override { return analytic; }
   bool HasHessian() const override { return analytic; }

   std::vector<double> Gradient(const std::vector<double> &x) const override
   {
      calls[1].Record(x);
      // A deliberately inconsistent derivative forces the combined minimizer's SIMPLEX fallback.
      if (constant)
         return {1.};
      const double u = x[0] - centerX;
      if (undefinedGradientAtMinimum && u == 0.)
         return {std::numeric_limits<double>::quiet_NaN()};
      if (!valley)
         return {2. * u};
      const double t = x[1] - centerY - u * u;
      return {2. * u - 40. * u * t, 20. * t};
   }

   double CurvatureX(const std::vector<double> &x) const
   {
      const double u = x[0] - centerX;
      return 2. - 40. * (x[1] - centerY - u * u) + 80. * u * u;
   }

   std::vector<double> G2(const std::vector<double> &x) const override
   {
      calls[2].Record(x);
      return valley ? std::vector<double>{CurvatureX(x), 20.} : std::vector<double>{2.};
   }

   std::vector<double> Hessian(const std::vector<double> &x) const override
   {
      calls[3].Record(x);
      if (!valley)
         return {2.};
      const double xy = -40. * (x[0] - centerX);
      return {CurvatureX(x), xy, xy, 20.};
   }
};

void Check(bool ok, const char *description, unsigned row)
{
   if (!ok) {
      std::cerr << "Row " << row << " failed: " << description << '\n';
      std::exit(1);
   }
}

void Report(unsigned row, const Objective &fcn, const FunctionMinimum &min, bool expectUnavailable)
{
   const auto &state = min.UserState();
   const double excess = fcn.Excess(state.Params());
   std::cout << row << ' ' << min.IsValid() << ' ' << min.IsAboveMaxEdm() << ' ' << min.HasReachedCallLimit() << ' '
             << min.NFcn() << ' ' << min.Error().GetStatus() << ' ' << state.CovarianceStatus() << ' ' << min.Fval() << ' '
             << min.Edm() << ' ' << excess << ' ' << trace.passes << ' ' << static_cast<int>(trace.stop) << ' '
             << trace.passMachineLimit << ' ' << trace.hesseMachineLimit << ' ' << trace.simplexReturned;
   const auto values = state.Params();
   for (unsigned i = 0; i < values.size(); ++i)
      std::cout << ' ' << values[i] << ' ' << state.Error(i);
   if (state.HasCovariance())
      for (double value : state.Covariance().Data())
         std::cout << ' ' << value;
   for (const auto &calls : fcn.calls)
      std::cout << ' ' << calls.count << ' ' << calls.hash;
   std::cout << '\n';

#ifdef CHECK_MIGRAD_INFO
   using Info = FunctionMinimum::MigradInfo;
   using Stop = Info::PassStop;
   using Edm = Info::EdmDecision;

   const auto info = min.GetMigradInfo();
   const bool hasMigradPass = !expectUnavailable && trace.passes > 0;
   constexpr std::array traceStops{Stop::Unavailable, Stop::EdmGoal, Stop::ZeroGradient, Stop::LineSearchStagnation,
                                   Stop::CallLimit, Stop::NonPositiveDefinite, Stop::NaNEdm};
   const auto loggedStop = traceStops[static_cast<unsigned>(trace.stop)];
   if (loggedStop != Stop::Unavailable || !hasMigradPass)
      Check(info.fLastPassStop == (hasMigradPass ? loggedStop : Stop::Unavailable), "pass stopping branch", row);
   Check(info.fPassAcceptedAtMachineLimit == (hasMigradPass && trace.passMachineLimit), "pass machine branch", row);
   Check(info.fHesseStoppedAtMachineLimit == (hasMigradPass && trace.hesseMachineLimit), "HESSE machine branch", row);
   if (!hasMigradPass || min.HasReachedCallLimit())
      Check(info.fEdmDecision == Edm::Unavailable, "EDM decision unavailable", row);
   else if (trace.finalAboveLimit)
      Check(info.fEdmDecision == Edm::AboveRelaxedGoal, "rejected EDM", row);
   else if (min.IsValid())
      Check(info.fEdmDecision == (min.Edm() <= 0.0002 ? Edm::AtGoal : Edm::WithinRelaxedGoal), "accepted EDM", row);
   else
      Check(info.fEdmDecision == Edm::Unavailable, "no final EDM decision", row);

   std::cerr << row << ' ' << static_cast<int>(info.fLastPassStop) << ' ' << static_cast<int>(info.fEdmDecision) << ' '
             << info.fPassAcceptedAtMachineLimit << ' ' << info.fHesseStoppedAtMachineLimit << '\n';
#else
   (void)expectUnavailable;
#endif
}

} // namespace

// The standalone printer can be replaced to observe existing branches without modifying the solver.
void MnPrint::Impl(MnPrint::Verbosity, const std::string &message)
{
   constexpr std::string_view prefix = "VariableMetricBuilder ";
   std::string_view text = message;
   if (!StartsWith(text, prefix)) {
      if (StartsWith(text, "CombinedMinimumBuilder Both migrad and method failed also at 2nd attempt"))
         trace.simplexReturned = true;
      return;
   }
   text.remove_prefix(prefix.size());
   if (StartsWith(text, "Start iterating...") || StartsWith(text, "Continue iterating...")) {
      ++trace.passes;
      trace.stop = Trace::Stop::Unseen;
      trace.passMachineLimit = false;
      trace.hesseMachineLimit = false;
   } else if (StartsWith(text, "No improvement in line search"))
      trace.stop = Trace::Stop::Stagnation;
   else if (StartsWith(text, "all derivatives are zero"))
      trace.stop = Trace::Stop::ZeroGradient;
   else if (StartsWith(text, "Edm is NaN"))
      trace.stop = Trace::Stop::NaNEdm;
   else if (StartsWith(text, "Matrix still not pos.def."))
      trace.stop = Trace::Stop::NonPositiveDefinite;
   else if (StartsWith(text, "Call limit exceeded") && trace.stop == Trace::Stop::Unseen)
      trace.stop = Trace::Stop::CallLimit;
   else if (StartsWith(text, "Exiting successfully") && trace.stop == Trace::Stop::Unseen)
      trace.stop = Trace::Stop::EdmGoal;
   else if (StartsWith(text, "Edm is limited by Machine accuracy"))
      trace.passMachineLimit = true;
   else if (StartsWith(text, "Reached machine accuracy limit"))
      trace.hesseMachineLimit = true;
   else if (StartsWith(text, "No convergence; Edm"))
      trace.finalAboveLimit = true;
}

int main()
{
   MnPrint::SetGlobalLevel(3);
   std::cout << std::hexfloat;
   unsigned row = 0;
   for (double offset : {0., 1.e3, 1.e4, 1.e6, 1.e12})
      for (double start : {0., 0.005, 0.015, 0.025, 0.1, 1.})
         for (double precision : {0., 1.e-10, 1.e-7})
            for (unsigned strategy : {0u, 1u, 2u})
               for (unsigned budget : {0u, 1u, 2u}) {
                  Objective fcn;
                  fcn.offset = offset;
                  MnUserParameterState state;
                  state.Add("x", start, 0.1);
                  if (precision > 0.)
                     state.SetPrecision(precision);
                  trace = {};
                  const auto min = MnMigrad(fcn, state, MnStrategy{strategy})(budget);
                  Check(min.NFcn() == static_cast<int>(fcn.calls[0].count), "actual objective count", row);
                  Report(row++, fcn, min, false);
               }

   std::mt19937 rng(4987);
   const auto uniform = [&] { return double(rng() >> 8) / 16777216.; };
   for (unsigned i = 0; i < 384; ++i) {
      const double centerX = uniform() - 0.5;
      const double centerY = uniform() - 0.5;
      const double startX = centerX + 4. * uniform() - 2.;
      const double startY = centerY + 4. * uniform() - 2.;
      for (bool analytic : {false, true})
         for (unsigned strategy : {0u, 1u, 2u}) {
            Objective fcn;
            fcn.valley = true;
            fcn.analytic = analytic;
            fcn.offset = i % 4 == 0 ? 0. : std::pow(10., i % 13);
            fcn.centerX = centerX;
            fcn.centerY = centerY;
            MnUserParameterState state;
            state.Add("x", startX, 0.1);
            state.Add("y", startY, 0.1);
            if (i % 3 == 0)
               state.SetPrecision(1.e-7);
            trace = {};
            auto min = MnMigrad(fcn, state, MnStrategy{strategy})(i % 5 == 0 ? 35 : 0);
            Report(row++, fcn, min, false);

            if (min.IsValid()) {
#ifdef CHECK_MIGRAD_INFO
               const auto oldInfo = min.GetMigradInfo();
#endif
               MnHesse{}(fcn, min, 1);
#ifdef CHECK_MIGRAD_INFO
               const auto after = min.GetMigradInfo();
               Check(after.fLastPassStop == oldInfo.fLastPassStop && after.fEdmDecision == oldInfo.fEdmDecision &&
                        after.fPassAcceptedAtMachineLimit == oldInfo.fPassAcceptedAtMachineLimit &&
                        after.fHesseStoppedAtMachineLimit == oldInfo.fHesseStoppedAtMachineLimit,
                     "explicit HESSE retained the search diagnostic", row);
#endif
               // Compare the subsequent HESSE state and its actual callbacks separately.
               std::cout << "H " << min.IsValid() << ' ' << min.NFcn() << ' ' << min.Edm() << ' '
                         << min.Error().GetStatus() << ' ' << fcn.calls[0].count << ' ' << fcn.calls[0].hash << '\n';
            }
         }
   }

   Objective flat;
   flat.constant = true;
   MnUserParameterState state;
   state.Add("x", 1., 0.1);
   trace = {};
   const auto fallback = MnMinimize(flat, state, MnStrategy{0})();
   Check(trace.simplexReturned && fallback.IsValid(), "combined minimizer returned SIMPLEX", row);
   Report(row++, flat, fallback, true);

   Objective undefined;
   undefined.undefinedGradientAtMinimum = true;
   state.SetValue("x", 0.01);
   trace = {};
   const auto previous = MnMigrad(undefined, state, MnStrategy{0})();
   Check(trace.stop == Trace::Stop::NaNEdm && previous.IsValid() && previous.UserState().Value(0) == 0.01,
         "NaN EDM stopped the pass and the previous point was accepted", row);
   Report(row++, undefined, previous, false);
}
