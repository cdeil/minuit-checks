#include "Axis.h"

#include <Minuit2/FCNBase.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnUserParameterState.h>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

struct Parabola final : FCNBase {
   const Axis &a;
   mutable std::vector<double> calls;

   explicit Parabola(const Axis &axis) : a(axis) {}

   double Up() const override { return 1.; }

   double operator()(const std::vector<double> &p) const override
   {
      const auto x = a.kind == Mode::Root ? p[0] : a(p[0]).value;
      calls.push_back(x);
      return (x - 1.5) * (x - 1.5);
   }
};

int main()
{
   std::cout << std::setprecision(17) << "width variant u spacing centre first second sigma calls\n";
   constexpr double x = 1.5, step = 0.1;
   for (double width : {4., 1.e9, 1.e12, 1.e14, 1.e16, 1.e24, 1.e32}) {
      for (Mode kind : {Mode::Root, Mode::Scaled}) {
         const bool bounded = kind == Mode::Root;
         const Axis axis(0., width, x, step, kind);
         MnUserParameterState state;
         if (bounded)
            state.Add("x", x, step, 0., width);
         else
            state.Add("u", axis.inverse(x), 0.5 * (axis.inverse(x + step) - axis.inverse(x - step)));
         const auto map = [&](double u) { return bounded ? state.Trafo().Int2ext(0, u) : axis(u).value; };
         const double u = state.IntParameters().at(0);
         const double next = std::nextafter(u, std::numeric_limits<double>::infinity());
         Parabola f(axis);
         const auto h = MnHesse{}(f, state);
         const auto sigma = h.HasCovariance() ? std::sqrt(h.Covariance()(0, 0)) * (bounded ? 1. : axis(u).derivative)
                                               : std::numeric_limits<double>::quiet_NaN();
         std::cout << width << (bounded ? " root " : " scaled ") << u << ' ' << map(next) - map(u) << ' '
                   << f.calls.at(0) << ' ' << f.calls.at(1) << ' ' << f.calls.at(2) << ' ' << sigma << ' '
                   << f.calls.size() << '\n';
      }
   }
}
