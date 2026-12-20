#pragma once

#include <algorithm>
#include <cmath>
#include <stdexcept>

enum class Mode { Root, Angle, Scaled, Cubic };

struct Axis {
   double lo, hi, step;
   bool upper;
   Mode kind;
   double scale;
   double end;

   Axis(double lower, double higher, double start, double error, Mode method)
       : lo(lower), hi(higher), step(error), upper(higher - start < start - lower), kind(method),
         scale(method == Mode::Angle ? 1. : std::sqrt(step / (hi - lo))),
         end(kind == Mode::Cubic ? (hi - lo) / step + 2. / 3. : (2. * std::atan(1.)) / scale)
   {
      if (!(lo < hi && step > 0. && 2. * step <= hi - lo && start >= lo && start <= hi))
         throw std::invalid_argument("unsupported test interval or step");
   }

   // The closer end of the interval maps to zero throughout this fit.
   double inverse(double x) const
   {
      const bool right = hi - x < x - lo;
      const double d = right ? hi - x : x - lo;
      if (hi - x == x - lo)
         return 0.5 * end;
      double u;
      if (kind == Mode::Cubic) {
         const double r = d / step;
         u = r + 1. / 3.;
         if (r < 2. / 3.) {
            u = std::sqrt(r);
            for (int i = 0; i < 32; ++i)
               u = std::sqrt(r / (1. - u / 3.));
         }
      } else {
         u = std::asin(std::sqrt(d / (hi - lo))) / scale;
      }
      return upper == right ? u : end - u;
   }

   struct Sample {
      double value;
      double derivative;
   };

   Sample operator()(double u) const
   {
      // Reflect across each turning point. Evaluate from the nearer endpoint.
      double t = std::abs(u);
      double slope = std::signbit(u) ? -1. : 1.;
      if (t > end) {
         t = std::fmod(t, 2. * end);
         if (t > end) {
            t = 2. * end - t;
            slope *= -1.;
         }
      }
      const bool far = t > 0.5 * end;
      if (far)
         t = end - t;
      double d, deriv;
      if (kind != Mode::Cubic) {
         const double angle = scale * t;
         const double sine = std::sin(angle);
         d = (hi - lo) * sine * sine;
         deriv = 2. * (scale * (hi - lo)) * sine * std::cos(angle);
      } else if (t < 1.) {
         d = step * t * t * (1. - t / 3.);
         deriv = step * t * (2. - t);
      } else {
         d = step * (t - 1. / 3.);
         deriv = step;
      }
      const double x = far != upper ? hi - d : lo + d;
      return {std::clamp(x, lo, hi), upper ? -slope * deriv : slope * deriv};
   }
};
