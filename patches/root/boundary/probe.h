#ifndef MINUIT_CHECKS_INWARD_PROBE
#define MINUIT_CHECKS_INWARD_PROBE

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>

namespace checks {

// The sweep mirrors upper bounds, so every domain starts at zero.
// A better feasible point contradicts convergence at this accuracy.
// Failing to find a better point cannot establish convergence.
enum class Method { Single, Geometric, Parabola };

template <class Cost>
bool improves(Cost cost, double x, double step, double width, double f0, Method method, int &calls)
{
   const bool lower = x < width / 2;
   const double room = lower ? width - x : x;
   const double distance = lower ? x : width - x;
   const double scale = std::min(step, width);
   if (distance > scale || !(scale > 0.))
      return false;

   auto change = [&](double h) {
      const double p = lower ? x + h : x - h;
      if (!(p >= 0. && p <= width && p != x && std::isfinite(p)))
         return 0.;
      ++calls;
      return cost(p) - f0;
   };
   constexpr double threshold = 0.01;
   if (method == Method::Single)
      return change(.01 * scale) < -threshold;

   if (method == Method::Geometric) {
      for (double fraction : {.01, .1, 1., 10.})
         if (change(std::min(fraction * scale, room)) < -threshold)
            return true;
      return false;
   }

   const double h = .01 * scale;
   const double a = change(h);
   if (a < -threshold)
      return true;
   const double b = change(2 * h);
   if (b < -threshold)
      return true;
   // Fit the values at 0, h and 2h, then check the actual cost at the vertex.
   const double curvature = b - 2 * a;
   if (!(curvature > 0.))
      return false;
   const double trial = h * (.5 - a / curvature);
   return trial > 0. && change(std::min({room, 10. * scale, trial})) < -threshold;
}

struct ProbeReport {
   int valid = 0, misses = 0;
   std::array<int, 3> caught{}, falseAlarm{}, calls{}, tested{};

   template <class Cost>
   void check(Cost cost, double x, double step, double width, double f0, double excess)
   {
      ++valid;
      const bool bad = !(excess >= -1.e-7 && excess <= .01);
      misses += bad;
      for (int k = 0; k < 3; ++k) {
         int n = 0;
         const bool found = improves(cost, x, step, width, f0, static_cast<Method>(k), n);
         tested[k] += n > 0;
         calls[k] += n;
         caught[k] += bad && found;
         falseAlarm[k] += !bad && found;
      }
   }

   void print() const
   {
      for (int k = 0; k < 3; ++k)
         std::printf("%d %d %d %d %d %d %d\n", k, valid, misses, tested[k], calls[k], caught[k], falseAlarm[k]);
   }
};

} // namespace checks

#endif
