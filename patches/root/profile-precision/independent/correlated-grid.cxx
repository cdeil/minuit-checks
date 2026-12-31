// Independent precision check with analytic one- and two-parameter profiles.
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
#include <random>
#include <vector>

using namespace ROOT::Minuit2;

struct Objective : FCNBase {
   double offset, up, linear, bend, alpha, beta, gamma, stiffness;
   std::array<double, 3> center, scale;
   double lo, hi;
   bool single;
   mutable unsigned calls = 0;

   template<class T>
   T Eval(const std::vector<double> &p) const
   {
      const auto x = static_cast<T>((p[0] - center[0]) / scale[0]);
      const auto y = static_cast<T>((p[1] - center[1]) / scale[1]);
      const auto z = static_cast<T>((p[2] - center[2]) / scale[2]);
      const auto v = y - T(linear) * x - T(bend) * x * x;
      const auto w = z - T(alpha) * x - T(beta) * y - T(gamma) * x * x;
      return T(up) * (T(offset) + x * x + v * v + T(stiffness) * w * w);
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return single ? Eval<float>(p) : Eval<double>(p);
   }

   double Up() const override { return up; }

   double Level(double x, double y) const
   {
      const double v = y - linear * x - bend * x * x;
      const double zFree = alpha * x + beta * y + gamma * x * x;
      const double w = zFree - std::clamp(zFree, lo, hi);
      return x * x + v * v + stiffness * w * w;
   }

   double Profile(double x) const
   {
      const double yFree = linear * x + bend * x * x;
      const double zFree = alpha * x + beta * yFree + gamma * x * x;
      const double w = zFree - std::clamp(zFree, lo, hi);
      return x * x + stiffness / (1. + stiffness * beta * beta) * w * w;
   }

   double Endpoint(int side, double cutoff, double level) const
   {
      double left = 0.;
      const double stop = std::min(cutoff, std::sqrt(level) + 1.e-10);
      for (int i = 1; i <= 500; ++i) {
         double right = stop * i / 500;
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
      return side * cutoff;
   }
};

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   const bool single = argc < 2 || std::atoi(argv[1]);
   const int count = argc > 2 ? std::atoi(argv[2]) : 7200;
   const int only = argc > 3 ? std::atoi(argv[3]) : -1;
   const unsigned budget = argc > 4 ? std::atoi(argv[4]) : 0;
   std::mt19937 rng(17011);
   const auto u = [&] { return double(rng()) / 4294967296.; };
   const auto symmetric = [&] { return 2. * u() - 1.; };
   constexpr double inf = std::numeric_limits<double>::infinity();
   constexpr std::array<double, 8> offsets = {0, 1, 16, 128, 1024, 4096, 8192, 16384};
   std::puts("id single strat offset bound up unit valid cov gap x0 lo hi true_lo true_hi fit_lo fit_hi valid_lo valid_hi limit_lo limit_hi max_lo max_hi new_lo new_hi calls_minos count_minos size level min_contour_calls all_contour_calls budget");
   for (int i = 0; i < count; ++i) {
      Objective f;
      f.single = single;
      f.offset = offsets[i % offsets.size()];
      const int strat = (i / 8) % 3;
      const int bound = (i / 24) % 4;
      const int unit = (i / 96) % 3;
      f.up = std::pow(10., 4. * symmetric());
      f.linear = 2. * symmetric();
      f.bend = 3. * symmetric();
      f.alpha = 2. * symmetric();
      f.beta = 2. * symmetric();
      f.gamma = 3. * symmetric();
      f.stiffness = std::pow(10., 1.5 * symmetric());
      f.center = {0.37, -0.83, 0.79};
      if (unit == 0)
         f.scale = {1., 1., 1.};
      else if (unit == 1)
         f.scale = {0.01, 0.3, 30.};
      else
         f.scale = {25., 0.2, 0.01};
      f.lo = bound == 1 ? -0.3 : -inf;
      f.hi = bound == 1 || bound == 2 ? 0.63 : inf;
      const double cutoff = bound == 3 ? 0.78 : inf;
      const std::array<double, 3> start = {0.12 * symmetric(), 0.12 * symmetric(), 0.12 * symmetric()};
      const std::array<double, 3> error = {0.15 + 0.1 * u(), 0.15 + 0.1 * u(), 0.15 + 0.1 * u()};
      if (only >= 0 && i != only)
         continue;
      MnUserParameterState s;
      for (int j = 0; j < 3; ++j)
         s.Add(std::array{"x", "y", "z"}[j], f.center[j] + start[j] * f.scale[j], error[j] * f.scale[j]);
      if (std::isfinite(f.lo))
         s.SetLimits(2, f.center[2] + f.lo * f.scale[2], f.center[2] + f.hi * f.scale[2]);
      else if (std::isfinite(f.hi))
         s.SetUpperLimit(2, f.center[2] + f.hi * f.scale[2]);
      if (std::isfinite(cutoff))
         s.SetUpperLimit(0, f.center[0] + cutoff * f.scale[0]);
      if (single)
         s.SetPrecision(1.e-7);
      const auto strategy = MnStrategy(strat);
      const auto m = MnMigrad(f, s, strategy)();
      const double x0 = (m.UserState().Value(0) - f.center[0]) / f.scale[0];
      const double gap = f.Eval<double>(m.UserState().Params()) / f.up - f.offset;
      const double minLevel = 1. + gap;
      MinosError e;
      unsigned before = f.calls;
      if (m.IsValid())
         e = MnMinos(f, m, strategy).Minos(0, budget);
      const auto actualMinos = f.calls - before;
      before = f.calls;
      double level = 0.;
      unsigned npoints = 0, reportedContour = 0;
      if (m.IsValid() && !budget) {
         const auto c = MnContours(f, m, strategy).Contour(0, 1, 8);
         npoints = c().size();
         for (auto [x, y] : c()) {
            const double X = (x - f.center[0]) / f.scale[0];
            const double Y = (y - f.center[1]) / f.scale[1];
            const double candidate = f.Level(X, Y);
            level = std::max(level, std::abs(candidate - minLevel));
            if (only >= 0)
               std::fprintf(stderr, "point (%.9g, %.9g), true profile level %.9g (target %.9g)\n",
                            X, Y, candidate, minLevel);
         }
         reportedContour = c.NFcn();
      }
      if (only >= 0) {
         std::fprintf(stderr,
            "linear=%.17g bend=%.17g alpha=%.17g beta=%.17g gamma=%.17g stiffness=%.17g start=(%.17g,%.17g,%.17g) error=(%.17g,%.17g,%.17g)\n",
            f.linear, f.bend, f.alpha, f.beta, f.gamma, f.stiffness, start[0], start[1], start[2], error[0], error[1], error[2]);
      }
      std::printf("%d %d %d %.0f %d %.17g %d %d %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %d %d %d %d %d %d %d %d %u %u %u %.17g %u %u %u\n",
                  i, single, strat, f.offset, bound, f.up, unit, m.IsValid(), m.UserState().CovarianceStatus(), gap, x0,
                  m.IsValid() ? x0 + e.Lower() / f.scale[0] : 0., m.IsValid() ? x0 + e.Upper() / f.scale[0] : 0., f.Endpoint(-1, inf, 1.), f.Endpoint(1, cutoff, 1.),
                  f.Endpoint(-1, inf, minLevel), f.Endpoint(1, cutoff, minLevel), e.LowerValid(), e.UpperValid(),
                  e.AtLowerLimit(), e.AtUpperLimit(), e.AtLowerMaxFcn(), e.AtUpperMaxFcn(), e.LowerNewMin(), e.UpperNewMin(),
                  actualMinos, e.NFcn(), npoints, level, reportedContour, f.calls - before, budget);
   }
}
