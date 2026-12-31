#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

namespace {
constexpr double inf = std::numeric_limits<double>::infinity();

struct Shoulder {
   double width;
   double location;

   template <class T>
   T Eval(T x) const
   {
      // Bregman difference of hypot(width, x - location), normalized
      // to second derivative two at zero and evaluated without subtraction.
      const T radius = std::hypot(T(width), T(location));
      const T shifted = std::hypot(T(width), x - T(location));
      return (T(2) * radius * x * x) / ((shifted + radius) - T(location) * x / radius);
   }
};

struct Model final : FCNBase {
   double offset, up, coupling, lower, upper;
   Shoulder scanned, nuisance;
   bool single;
   mutable unsigned calls = 0, nonfinite = 0;

   template <class T>
   T Relative(T x, T y) const
   {
      return (scanned.Eval(x) + nuisance.Eval(y - T(coupling) * x)) * T(up);
   }

   double Up() const override { return up; }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      if (!std::isfinite(p[0]) || !std::isfinite(p[1]))
         ++nonfinite;
      return single ? float(offset) + Relative(float(p[0]), float(p[1]))
                    : offset + Relative(p[0], p[1]);
   }

   double Profile(double x) const
   {
      return Relative(x, std::clamp(coupling * x, lower, upper));
   }

   double Endpoint(int side, double target) const
   {
      double inside = 0.;
      double outside = 1.;
      while (Profile(side * outside) < target)
         outside *= 2.;
      for (unsigned i = 0; i < 55; ++i) {
         const double center = 0.5 * (inside + outside);
         if (Profile(side * center) < target)
            inside = center;
         else
            outside = center;
      }
      return 0.5 * side * (inside + outside);
   }
};
}

int main(int argc, char **argv)
{
   const bool single = argc < 2 || std::atoi(argv[1]);
   const int only = argc > 2 ? std::atoi(argv[2]) : -1;
   MnPrint::SetGlobalLevel(-1);
   std::puts("id single strat offset up coupling width location nwidth nlocation bound start valid cov gap x0 y0 "
             "lo hi true_lo true_hi fit_lo fit_hi level_lo level_hi valid_lo valid_hi calls counted nonfinite");
   int id = -1;
   for (unsigned strategy : {1u, 2u})
   for (double offset : {0., 64., 256., 1024., 4096.})
   for (double up : {0.5, 1., 16.})
   for (double coupling : {0., 0.5, 2.})
   for (double width : {0.06, 0.2, 1.})
   for (double location : {-0.4, 0., 0.4})
   for (double nwidth : {0.06, 0.4, 1.})
   for (double nlocation : {-0.28, 0., 0.28})
   for (int bound : {0, 1, 2})
   for (int displaced : {0, 1}) {
      ++id;
      if (only >= 0 && id != only)
         continue;
      Model f;
      f.offset = offset;
      f.up = up;
      f.coupling = coupling;
      f.scanned = {width, location};
      f.nuisance = {nwidth, nlocation};
      f.lower = bound == 0 ? -inf : bound == 1 ? -0.4 : -0.12;
      f.upper = bound == 1 ? 0.8 : inf;
      f.single = single;

      MnUserParameterState state;
      state.Add("x", displaced ? 0.06 : 0., 0.15);
      state.Add("y", displaced ? -0.08 : 0., 0.15);
      if (bound == 1)
         state.SetLimits(1, f.lower, f.upper);
      if (bound == 2)
         state.SetLowerLimit(1, f.lower);
      if (single)
         state.SetPrecision(1.e-7);
      const auto m = MnMigrad(f, state, MnStrategy{strategy})();
      const double x = m.UserState().Value(0);
      const double y = m.UserState().Value(1);
      const double gap = f.Relative(x, y);
      const unsigned before = f.calls;
      const unsigned nonfiniteBefore = f.nonfinite;
      MinosError error;
      if (m.IsValid())
         error = MnMinos(f, m, strategy).Minos(0);
      const double lo = m.IsValid() ? x + error.Lower() : 0.;
      const double hi = m.IsValid() ? x + error.Upper() : 0.;
      const double roundedTarget = m.Fval() - f.offset + up;
      const double target = std::isfinite(roundedTarget) && roundedTarget > 0. ? roundedTarget : up;
      std::printf(
         "%d %d %u %.0f %.1f %.2f %.2f %.2f %.2f %.2f %d %d %d %d %.17g %.17g %.17g "
         "%.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %d %d %u %u %u\n",
         id, single, strategy, offset, up, coupling, width, location, nwidth, nlocation, bound, displaced,
         m.IsValid(), m.UserState().CovarianceStatus(), gap / up, x, y,
         lo, hi, f.Endpoint(-1, up), f.Endpoint(1, up),
         f.Endpoint(-1, target), f.Endpoint(1, target),
         f.Profile(lo) / up, f.Profile(hi) / up, error.LowerValid(), error.UpperValid(),
         f.calls - before, error.NFcn(), f.nonfinite - nonfiniteBefore);
   }
}
