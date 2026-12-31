#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <iostream>

using namespace ROOT::Minuit2;

struct ProjectedBowl final : FCNBase {
   double amplitude = 2.3138;
   double center = 0.7192;
   double width = 0.3555;
   double tilt = -0.2824;
   double spread = -1.1326;
   double up = 0.6155;
   double U(double x, double y) const
   {
      const auto t = std::tanh((y - center) / width);
      const auto m = tilt * y + amplitude * (t + std::tanh(center / width));
      return (x - m) / std::exp(spread * t);
   }
   double Nuisance(double x, double y) const
   {
      const auto u = U(x, y);
      return (0.25 + std::abs(tilt)) * u + 0.9 * std::tanh(3 * y) + 0.75 * y * y - 0.25 * u * u;
   }
   double Profile(double x, double y) const
   {
      const auto u = U(x, y);
      return u * u + y * y;
   }
   double operator()(const std::vector<double> &p) const override
   {
      // For every (x,y), the global minimum in z has q=0. The local
      // minimum at q=1 adds 0.15 Up without moving the projected point.
      const auto q = p[2] - Nuisance(p[0], p[1]);
      return Profile(p[0], p[1]) + up * q * q * ((q - 1.) * (q - 1.) + .3 * (1.5 - q));
   }
   double Up() const override { return up; }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   ProjectedBowl fcn;
   constexpr double x = 0.0499, y = 0.4084;
   MnUserParameterState state;
   state.Add("x", x, .1);
   state.Add("y", y, .1);
   state.Add("z", fcn.Nuisance(x,y), .1);
   const auto minimum = MnMigrad(fcn, state)(0, .01);
   if (!minimum.IsValid())
      return 1;
   const auto points = MnContours(fcn, minimum)(0, 1, 8);
   double worst = 0;
   for (auto [x, y] : points)
      worst = std::max(worst, std::abs(fcn.Profile(x,y) / fcn.Up() - 1.));
   std::cout << points.size() << " " << worst << "\n";
}
