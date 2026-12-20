// Same two-parameter problem and scoring as methods.py, directly in ROOT.
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameterState.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <stdexcept>
#include <vector>

using namespace ROOT::Minuit2;
constexpr double inf = std::numeric_limits<double>::infinity();

struct Problem final : FCNBase {
   double goal, step, width;
   bool curved, analytical;
   mutable double first;
   mutable unsigned calls = 0;

   Problem(double g, double h, double w, bool c, bool a)
       : goal(g), step(h), width(w), curved(c), analytical(a)
   {
   }

   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      if (!calls++)
         first = p[0];
      if (!(p[0] >= 0. && p[0] <= width && std::isfinite(p[0]) && std::isfinite(p[1])))
         throw std::domain_error("infeasible trial");
      return cost(p[0], p[1]);
   }
   double cost(double x, double y) const
   {
      const auto z = (x - goal) / step;
      const auto r = y - 0.8 * (curved ? std::asinh(z) : z);
      return z * z + r * r;
   }
   bool HasGradient() const override { return analytical; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const auto z = (p[0] - goal) / step;
      const auto r = p[1] - 0.8 * (curved ? std::asinh(z) : z);
      const auto c = curved ? 0.8 / std::hypot(1., z) : 0.8;
      return {2. * (z - c * r) / step, 2. * r};
   }
};

int main()
{
   std::printf("bits %d\n", std::numeric_limits<long double>::digits);
   for (bool analytical : {true, false}) {
      for (bool far : {false, true}) {
         int n = 0, passed = 0, wrong = 0, eligible = 0, accurate = 0, outside = 0;
         for (double width : {inf, 4., 1.e9, 1.e14}) {
            if (far && (width == inf || width == 4.))
               continue;
            std::vector<double> starts = {0., 1.e-12, .3, 3.8};
            if (width == 4.)
               starts.push_back(4.);
            if (far)
               starts = {.8 * width, width};
            for (double goal : {-1.5, -.01, 0., .01, .3, 1.5, 3.99, 4.5}) {
               for (double step : {.1, 1.}) {
                  for (double start : starts) {
                     for (bool curved : {false, true}) {
                        Problem f(goal, step, width, curved, analytical);
                        const bool interior = std::min(goal, width - goal) >= step;
                        n++;
                        eligible += interior;
                        MnUserParameterState state;
                        if (width == inf) {
                           state.Add("x", start, step);
                           state.SetLowerLimit(0, 0.);
                        } else
                           state.Add("x", start, step, 0., width);
                        state.Add("y", 1., 1.);
                        try {
                           auto m = MnMigrad(f, state)(1000);
                           const auto &h = m.UserState();
                           const double x = h.Value(0), y = h.Value(1);
                           const double z = (std::clamp(goal, 0., width) - goal) / step;
                           const double excess = f.cost(x, y) - z * z;
                           const bool good =
                               m.IsValid() && x >= 0. && x <= width && excess >= -1.e-8 && excess <= .01;
                           const double sigma = h.HasCovariance() ? std::sqrt(h.Covariance()(0, 0)) : -1.;
                           passed += good;
                           wrong += m.IsValid() && !good;
                           accurate +=
                               good && interior && m.HasAccurateCovar() && std::abs(sigma / step - 1.) < .01;
                           std::printf("trial %d %d %g %g %g %g %d %d %d %.16g %.16g %.16g %.16g %u\n",
                                       analytical, far, width, goal, step, start, curved, good, m.IsValid(),
                                       f.first, x, excess, sigma, f.calls);
                        } catch (const std::domain_error &) {
                           ++outside;
                        }
                     }
                  }
               }
            }
         }
         std::printf("result %d %d %d %d %d %d %d %d\n", analytical, far, n, passed, wrong, eligible,
                     accurate, outside);
      }
   }
}
