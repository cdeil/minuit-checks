#include "Axis.h"

#include <algorithm>
#include <cmath>
#include <stdexcept>

void check(bool condition)
{
   if (!condition)
      throw std::runtime_error("axis check failed");
}

int main()
{
   for (Mode kind : {Mode::Angle, Mode::Scaled, Mode::Cubic}) {
      for (double width : {4., 1.e9, 1.e16}) {
         const Axis lower(0., width, 0., 0.1, kind);
         const Axis upper(-width, 0., 0., 0.1, kind);
         for (double x : {0., 1.e-24, 1.e-12, 0.01, 0.1, 1.5, width / 2., 0.85 * width, width}) {
            const auto u = lower.inverse(x);
            const auto a = lower(u);
            check(std::abs(a.value - x) <= 1.e-13 * x);
            check(a.value == -upper(u).value);
            check(a.derivative == -upper(u).derivative);
            check(u == upper.inverse(-x));
            check(a.value == lower(-u).value);
            check(a.derivative == -lower(-u).derivative);
            if (x != 0. && x != width) {
               const double h = 1.e-5 * std::min(u, lower.end - u);
               const double slope = (lower(u + h).value - lower(u - h).value) / (2. * h);
               check(std::abs(a.derivative - slope) < 1.e-7 * std::abs(a.derivative));
            }
         }
         for (int i = -500; i <= 500; ++i) {
            const double u = lower.end * (i / 100.);
            const auto x = lower(u);
            check(0. <= x.value && x.value <= width);
            if (i % 100 != 0) {
               const double h = 1.e-6 * lower.end;
               const double slope = (lower(u + h).value - lower(u - h).value) / (2. * h);
               check(std::abs(x.derivative - slope) < 1.e-7 * std::abs(x.derivative));
            }
         }
      }
   }
}
