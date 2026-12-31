#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnFunctionCross.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"

#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <string_view>

using namespace ROOT::Minuit2;

namespace {

struct Quadratic final : FCNBase {
   double offset = 16.;
   bool roundToFloat = true;
   mutable unsigned calls = 0;
   mutable unsigned nonfinite = 0;

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      nonfinite += !std::isfinite(p[0]) || !std::isfinite(p[1]);
      const double dx = p[0] - p[1];
      const double value = offset + dx * dx;
      const double result = roundToFloat ? static_cast<float>(value) : value;
      return result;
   }

   double Up() const override { return 1.; }
};

inline MnUserParameterState InitialState(double x, double step, double y = 0., double precision = 0.)
{
   MnUserParameterState state;
   state.Add("x", x, step);
   state.Add("y", y, .1);
   state.Fix(1);
   if (precision)
      state.SetPrecision(precision);
   return state;
}

inline FunctionMinimum Fit(const Quadratic &f, const MnUserParameterState &state, double tolerance, unsigned strategy = 0,
                    unsigned budget = 120)
{
   MnMigrad migrad(f, state, MnStrategy(strategy));
   return migrad(budget, tolerance);
}

bool Report(const char *label, Quadratic &f, const MnCross &cross, bool valid, bool atLimit, bool atMaxFcn,
            bool newMinimum, unsigned calls, unsigned nonfinite)
{
   std::cout << label << " valid=" << cross.IsValid() << " limit=" << cross.AtLimit()
             << " maxfcn=" << cross.AtMaxFcn() << " newmin=" << cross.NewMinimum()
             << " calls=" << f.calls << " nfcn=" << cross.NFcn() << " nonfinite=" << f.nonfinite
             << " fval=" << cross.State().Fval() << '\n';
   const bool pass = cross.IsValid() == valid && cross.AtLimit() == atLimit && cross.AtMaxFcn() == atMaxFcn &&
                     cross.NewMinimum() == newMinimum && f.calls == calls && f.calls == cross.NFcn() &&
                     f.nonfinite == nonfinite;
   f.calls = f.nonfinite = 0;
   return pass;
}

} // namespace

int main(int argc, char **argv)
{
   if (argc != 2 || (std::string_view(argv[1]) != "base" && std::string_view(argv[1]) != "guarded"))
      return EXIT_FAILURE;
   const bool guarded = std::string_view(argv[1]) == "guarded";
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   Quadratic f;
   const auto minimum = Fit(f, InitialState(.00323, .03125), .1);
   if (!minimum.IsValid() || f.calls != 8 || f.nonfinite || !std::isnan(minimum.UserState().Error(0)))
      return EXIT_FAILURE;
   f.calls = f.nonfinite = 0;
   const std::vector<unsigned> scan{1};
   const std::vector<double> center{.01};
   const std::vector<double> direction{.1};
   const std::vector<double> limitCenter{.2};
   const MnStrategy strategy(0);
   auto cross = MnFunctionCross(f, minimum.UserState(), minimum.Fval(), strategy)(scan, center, direction, .1, 120);
   bool ok = Report("rounded restart", f, cross, false, false, false, false, guarded ? 1 : 16, guarded ? 0 : 15);

   MnUserParameterState finite = InitialState(.1, .1);
   f.roundToFloat = false;
   cross = MnFunctionCross(f, finite, 16., strategy)(scan, center, direction, .1, 1);
   ok &= Report("finite call limit", f, cross, false, false, true, false, 5, 0);

   finite.Fix(0);
   finite.SetUpperLimit(1, .2);
   cross = MnFunctionCross(f, finite, 16., strategy)(scan, limitCenter, direction, .1, 120);
   ok &= Report("finite parameter limit", f, cross, true, true, false, false, 1, 0);
   cross = MnFunctionCross(f, finite, 17., strategy)(scan, center, direction, .1, 120);
   ok &= Report("finite new minimum", f, cross, false, false, false, true, 1, 0);
   return ok ? EXIT_SUCCESS : EXIT_FAILURE;
}
