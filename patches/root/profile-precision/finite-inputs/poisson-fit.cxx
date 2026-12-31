#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>

using namespace ROOT::Minuit2;

namespace {

constexpr std::array<double, 6> bin{-2.5, -1.5, -.5, .5, 1.5, 2.5};
constexpr std::array<unsigned, 6> count{667, 743, 713, 741, 780, 832};
const double totalCounts = std::accumulate(count.begin(), count.end(), 0.);

enum class Objective { RawFloat, RawDouble, DevianceFloat };

struct SpectralCounts final : FCNBase {
   explicit SpectralCounts(Objective kind) : kind(kind) {}
   Objective kind;
   mutable unsigned calls = 0;
   mutable unsigned nonfinite = 0;
   mutable unsigned nonpositive = 0;

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      if (!std::isfinite(p[0]) || !std::isfinite(p[1]))
         ++nonfinite;
      double value = 0.;
      for (unsigned i = 0; i < bin.size(); ++i) {
         const double rate = p[0] + p[1] * bin[i];
         const double n = count[i];
         if (rate <= 0.)
            ++nonpositive;
         if (kind == Objective::DevianceFloat) {
            const double residual = rate - n;
            value += 2. * (residual - n * std::log1p(residual / n));
         } else {
            value += 2. * (rate - n * std::log(rate));
         }
      }
      return kind == Objective::RawDouble ? value : static_cast<float>(value);
   }

   double Up() const override { return 1.; }
};

template <class Function>
double BisectIncreasing(Function f, double lo, double hi)
{
   if (!(f(lo) <= 0. && f(hi) >= 0.))
      return std::numeric_limits<double>::quiet_NaN();
   for (unsigned i = 0; i < 80; ++i) {
      const double mid = (lo + hi) / 2.;
      if (f(mid) < 0.)
         lo = mid;
      else
         hi = mid;
   }
   return (lo + hi) / 2.;
}

double InterceptScore(double a, double b)
{
   double value = 0.;
   for (unsigned i = 0; i < bin.size(); ++i)
      value += 1. - count[i] / (a + b * bin[i]);
   return value;
}

double SlopeScore(double a, double b)
{
   double value = 0.;
   for (unsigned i = 0; i < bin.size(); ++i)
      value += bin[i] * (1. - count[i] / (a + b * bin[i]));
   return value;
}

double DeltaLikelihood(double a, double b, double bestA, double bestB)
{
   double value = 0.;
   for (unsigned i = 0; i < bin.size(); ++i) {
      const double bestRate = bestA + bestB * bin[i];
      const double diff = a + b * bin[i] - bestRate;
      value += 2. * (diff - count[i] * std::log1p(diff / bestRate));
   }
   return value;
}

struct ExactFit {
   double a;
   double b;

   double Profile(double slope) const
   {
      const double interceptBoundary = 2.5 * std::abs(slope);
      const double intercept = BisectIncreasing([&](double value) { return InterceptScore(value, slope); },
                                               interceptBoundary + 1.e-6, interceptBoundary + totalCounts);
      return DeltaLikelihood(intercept, slope, a, b);
   }
};

void Check(Objective kind, const char *description, const ExactFit &exact)
{
   SpectralCounts fcn(kind);
   MnUserParameterState state;
   state.Add("intercept", 744., 8.);
   state.Add("slope", 29., 4.);
   const auto minimum = MnMigrad(fcn, state, MnStrategy(0))(180, .1);
   const auto &fit = minimum.UserState();
   std::cout << description << " valid=" << minimum.IsValid() << " fval=" << minimum.Fval() << " calls=" << fcn.calls
             << " reported=" << minimum.NFcn() << " nonfinite=" << fcn.nonfinite << " nonpositive=" << fcn.nonpositive
             << " a=" << fit.Value(0) << " b=" << fit.Value(1) << " errors=" << fit.Error(0) << ',' << fit.Error(1)
             << " delta=" << DeltaLikelihood(fit.Value(0), fit.Value(1), exact.a, exact.b) << '\n';
   if (!minimum.IsValid())
      return;

   fcn.calls = fcn.nonfinite = fcn.nonpositive = 0;
   const auto profile = MnMinos(fcn, minimum, 0).Minos(1, 180, .1);
   const double lower = fit.Value(1) + profile.Lower();
   const double upper = fit.Value(1) + profile.Upper();
   std::cout << " MINOS flags=" << profile.LowerValid() << profile.UpperValid() << " calls=" << fcn.calls
             << " reported=" << profile.NFcn() << " nonfinite=" << fcn.nonfinite << " nonpositive=" << fcn.nonpositive
             << " endpoints=" << lower << ',' << upper << " levels=" << exact.Profile(lower) << ','
             << exact.Profile(upper) << '\n';

   fcn.calls = fcn.nonfinite = fcn.nonpositive = 0;
   const auto contour = MnContours(fcn, minimum, 0).Contour(0, 1, 12);
   double maxLevelError = 0.;
   for (const auto &[a, b] : contour())
      maxLevelError = std::max(maxLevelError, std::abs(DeltaLikelihood(a, b, exact.a, exact.b) - 1.));
   std::cout << " contour points=" << contour().size() << " calls=" << fcn.calls << " reported=" << contour.NFcn()
             << " nonfinite=" << fcn.nonfinite << " nonpositive=" << fcn.nonpositive
             << " max level error=" << maxLevelError << '\n';
}

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   const double a = totalCounts / count.size();
   const double slopeLimit = (1. - 1.e-12) * a / 2.5;
   const double b = BisectIncreasing([&](double value) { return SlopeScore(a, value); }, -slopeLimit, slopeLimit);
   const ExactFit exact{a, b};
   const double lower = BisectIncreasing([&](double value) { return 1. - exact.Profile(value); }, b - 80., b);
   const double upper = BisectIncreasing([&](double value) { return exact.Profile(value) - 1.; }, b, b + 80.);
   std::cout << "Profile reference a=" << a << " b=" << b << " endpoints=" << lower << ',' << upper << " levels="
             << exact.Profile(lower) << ',' << exact.Profile(upper) << '\n';
   Check(Objective::RawFloat, "Raw binary32", exact);
   Check(Objective::RawDouble, "Raw binary64", exact);
   Check(Objective::DevianceFloat, "Centered binary32", exact);
}
