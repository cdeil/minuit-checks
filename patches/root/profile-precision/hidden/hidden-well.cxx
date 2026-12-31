#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string_view>
#include <utility>
#include <vector>

using namespace ROOT::Minuit2;

namespace {
constexpr double up = 0.5;
constexpr double hiddenSigma = 4.5;
constexpr double radius = 0.5;
const double minimum = 200. * (std::log(2.) + 0.5);
const double width = 2. * std::sqrt(std::expm1(up / 100.));

using Sample = std::array<double, 3>;
using Transcript = std::vector<Sample>;

double HiddenLevel(double delta)
{
   const double z = delta / width;
   return up * (0.25 + z * z / 16.);
}

double ExactLevel(double x, bool hidden)
{
   const double delta = x - 1.;
   const double gaussian = 100. * std::log1p(delta * delta / 4.);
   return hidden ? std::min(gaussian, HiddenLevel(delta)) : gaussian;
}

struct Gaussian : FCNBase {
   Gaussian(bool hidden, bool single) : fHidden(hidden), fSingle(single) {}
   double Up() const override { return up; }

   double operator()(const std::vector<double> &p) const override
   {
      const auto x = p[0];
      const auto y = p[1];
      const auto d = x - 1.;
      const auto df = static_cast<float>(d);
      const auto yf = static_cast<float>(y);
      double value;
      if (fSingle)
         value = 200.f * (std::log(yf) + 0.5f * (4.f + df * df) / (yf * yf));
      else
         value = 200. * (std::log(y) + 0.5 * (4. + d * d) / (y * y));
      const auto u = (y - hiddenSigma) / radius;
      if (fHidden && std::abs(u) < 1.) {
         const auto w = std::exp(-u * u / (1. - u * u));
         const auto branch = minimum + HiddenLevel(d) + std::pow(y - hiddenSigma, 2);
         value = (1. - w) * value + w * branch;
         if (fSingle)
            value = static_cast<float>(value);
      }
      fTrace.push_back({x, y, value});
      return value;
   }

   mutable Transcript fTrace;
   bool fHidden;
   bool fSingle;
};

struct Result {
   Transcript trace;
   bool validRun;
   bool upperValid;
   double relativeWidthError;
};

Result Run(bool hidden, bool single)
{
   Gaussian gaussian(hidden, single);
   MnUserParameterState state;
   state.Add("mu", 1., 0.1);
   state.Add("sigma", 2., 0.1);
   state.SetLowerLimit(1, 0.1);
   if (single)
      state.SetPrecision(1.e-7);
   const MnStrategy strategy(1);
   const auto fit = MnMigrad(gaussian, state, strategy)();
   if (!fit.IsValid()) {
      std::fprintf(stderr, "Parent fit failed\n");
      return {std::move(gaussian.fTrace), false, false, 0.};
   }
   const auto before = gaussian.fTrace.size();
   const auto upper = MnMinos(gaussian, fit, strategy).Upval(0);
   const double center = fit.UserState().Value(0);
   const MinosError error(0, center, MnCross(), upper);
   const auto x = center + error.Upper();
   const double exactWidth = width * (hidden ? std::sqrt(12.) : 1.);
   const auto exact = 1. + exactWidth;
   auto byY = [](const auto &a, const auto &b) { return a[1] < b[1]; };
   const auto range = std::minmax_element(gaussian.fTrace.begin(), gaussian.fTrace.end(), byY);
   const double levelError = std::abs(ExactLevel(exact, hidden) - up);
   if (!(levelError < 1.e-12))
      std::fprintf(stderr, "Analytic endpoint residual %.17g\n", levelError);
   std::printf(
      "%s %s parent=%d upper=%d end=%.12g exact=%.12g level/Up=%.12g calls=%zu+%zu reported=%u sigma=[%.12g, %.12g]\n",
      single ? "float" : "double", hidden ? "hidden" : "gaussian", int(fit.IsValid()), int(upper.IsValid()),
      x, exact, ExactLevel(x, hidden) / up, before, gaussian.fTrace.size() - before, upper.NFcn(),
      (*range.first)[1], (*range.second)[1]);
   const bool validRun = gaussian.fTrace.size() - before == upper.NFcn() && levelError < 1.e-12;
   return {std::move(gaussian.fTrace), validRun, upper.IsValid(),
           std::abs((x - exact) / exactWidth)};
}

bool Identical(const Transcript &a, const Transcript &b)
{
   return a.size() == b.size() && std::equal(a.begin(), a.end(), b.begin(), [](const auto &x, const auto &y) {
             return std::memcmp(x.data(), y.data(), x.size() * sizeof(double)) == 0;
          });
}
} // namespace

int main(int argc, char **argv)
{
   if (argc != 2 || (std::string_view(argv[1]) != "base" && std::string_view(argv[1]) != "profile-quartic"))
      return 2;
   const bool retry = std::string_view(argv[1]) == "profile-quartic";
   bool ok = true;
   MnPrint::SetGlobalLevel(-1);
   for (bool single : {true, false}) {
      const auto plain = Run(false, single);
      const auto hidden = Run(true, single);
      const bool same = Identical(plain.trace, hidden.trace);
      const bool expectedValid = !single || retry;
      std::printf("%s transcript identical: %d\n", single ? "float" : "double", int(same));
      ok = ok && same && plain.validRun && hidden.validRun && plain.upperValid == expectedValid &&
           hidden.upperValid == expectedValid && plain.relativeWidthError < 0.001 && hidden.relativeWidthError > 0.70;
   }
   return ok ? 0 : 1;
}
