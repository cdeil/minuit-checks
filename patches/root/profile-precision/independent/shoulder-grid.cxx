// Independent precision check on monotone profiles with an adjustable shoulder.
#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

struct Shoulder : FCNBase {
   double offset, up, linear, bend, sharpness, mix, base, lo, hi;
   bool single;
   mutable unsigned calls = 0;

   template<class T>
   T Eval(T x, T y, bool relative = false) const
   {
      const auto dx2 = x * x;
      const auto d = y - T(linear) * x - T(bend) * dx2;
      const auto px = dx2 * (1 + T(mix) * (5 + x * (-8 + 3 * x)));
      const auto py = d * d * (T(base) + T(sharpness) * d + T(1.05 * sharpness * sharpness / base) * d * d);
      return relative ? px + py : T(up) * (T(offset) + px + py);
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return single ? Eval<float>(p[0], p[1]) : Eval<double>(p[0], p[1]);
   }

   double Up() const override { return up; }

   double Profile(double x) const
   {
      const double y = std::clamp(linear * x + bend * x * x, lo, hi);
      return Eval<double>(x, y, true);
   }

   double Endpoint(int side, double level) const
   {
      if (side > 0 && level == 1. && !std::isfinite(lo) && !std::isfinite(hi))
         return 1.;
      double left = 0.;
      for (int i = 1; i <= 1000; ++i) {
         double right = 0.003 * i;
         if (Profile(side * right) >= level) {
            for (int j = 0; j < 50; ++j) {
               double mid = (left + right) / 2.;
               if (Profile(side * mid) < level)
                  left = mid;
               else
                  right = mid;
            }
            return side * (left + right) / 2.;
         }
         left = right;
      }
      return 3 * side;
   }
};

int main(int argc, char **argv)
{
   const bool single = argc < 2 || std::atoi(argv[1]);
   const int only = argc > 2 ? std::atoi(argv[2]) : -1;
   MnPrint::SetGlobalLevel(argc > 3 ? std::atoi(argv[3]) : -1);
   constexpr double inf = std::numeric_limits<double>::infinity();
   std::puts("id single strat off up slope bend cubic mix stiffness bounds start valid cov gap x0 lo hi true_lo true_hi fit_lo fit_hi valid_lo valid_hi limit_lo limit_hi max_lo max_hi new_lo new_hi calls_minos count_minos size level min_contour_calls all_contour_calls");
   int id = -1;
   for (int strat : {1, 2})
   for (double offset : {0., 4., 64., 256., 1024., 4096.})
   for (double up : {0.5, 1., 32.})
   for (double linear : {0., 0.5, 2.})
   for (double bend : {0., 0.5, 2.})
   for (double sharpness : {0., 0.1, 0.5, 2.})
   for (double mix : {0., 0.9, 0.99, 1.})
   for (double base : {0.2, 1., 4.})
   for (int bounds : {0, 1})
   for (double start : {0., 0.04, -0.07}) {
      ++id;
      if (only >= 0 && id != only)
         continue;
      Shoulder f;
      f.single = single;
      f.offset = offset;
      f.up = up;
      f.linear = linear;
      f.bend = bend;
      f.sharpness = sharpness;
      f.mix = mix;
      f.base = base;
      f.lo = bounds ? -0.4 : -inf;
      f.hi = bounds ? 1.25 : inf;
      MnUserParameterState state;
      state.Add("x", start, 0.2);
      state.Add("y", start + 0.03, 0.2);
      if (bounds)
         state.SetLimits(1, f.lo, f.hi);
      if (single)
         state.SetPrecision(1.e-7);
      const auto strategy = MnStrategy(strat);
      const auto m = MnMigrad(f, state, strategy)();
      const double x0 = m.UserState().Value(0);
      const double gap = f.Eval<double>(m.UserState().Value(0), m.UserState().Value(1), true);
      const double minLevel = 1. + gap;
      MinosError e;
      unsigned before = f.calls;
      if (m.IsValid())
         e = MnMinos(f, m, strategy).Minos(0);
      const auto actualMinos = f.calls - before;
      before = f.calls;
      double level = 0.;
      unsigned npoints = 0, reportedContour = 0;
      if (only >= 0 && m.IsValid()) {
         const auto c = MnContours(f, m, strategy).Contour(0, 1, 8);
         npoints = c().size();
         for (auto [x, y] : c()) {
            const double atPoint = f.Eval<double>(x, y, true);
            level = std::max(level, std::abs(atPoint - minLevel));
            std::fprintf(stderr, "point (%.9g, %.9g), level %.9g (target %.9g)\n", x, y, atPoint, minLevel);
         }
         reportedContour = c.NFcn();
      }
      std::printf("%d %d %d %.0f %.1f %.1f %.1f %.1f %.2f %.1f %d %.2f %d %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %d %d %d %d %d %d %d %d %u %u %u %.17g %u %u\n",
                  id, single, strat, offset, up, linear, bend, sharpness, mix, base, bounds, start,
                  m.IsValid(), m.UserState().CovarianceStatus(), gap, x0,
                  m.IsValid() ? x0 + e.Lower() : 0., m.IsValid() ? x0 + e.Upper() : 0., f.Endpoint(-1, 1.), f.Endpoint(1, 1.),
                  f.Endpoint(-1, minLevel), f.Endpoint(1, minLevel), e.LowerValid(), e.UpperValid(), e.AtLowerLimit(),
                  e.AtUpperLimit(), e.AtLowerMaxFcn(), e.AtUpperMaxFcn(), e.LowerNewMin(), e.UpperNewMin(), actualMinos,
                  e.NFcn(), npoints, level, reportedContour, f.calls - before);
   }
}
