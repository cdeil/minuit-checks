#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

double square(double value)
{
   return value * value;
}

class WarpedSurface : public FCNBase {
public:
   // A shear and positive scale of x at fixed y leave a known circular level
   // in the coordinates (u,v). Every level is a smooth simple closed curve.
   int family = 0;
   double amplitude = 0.;
   double center = 0.;
   double width = 1.;
   double tilt = 0.;
   double spread = 0.;
   double up = 1.;
   mutable unsigned calls = 0;

   double centerline(double v) const
   {
      if (family == 0)
         return tilt * v + amplitude * v * std::exp(-square((v - center) / width));
      if (family == 1)
         return tilt * v + amplitude * (
            std::tanh((v - center) / width) + std::tanh(center / width));
      return tilt * v + amplitude * v * v / (1. + square((v - center) / width));
   }

   double scale(double v) const
   {
      return std::exp(spread * std::tanh((v - center) / width));
   }

   double x(double u, double v) const
   {
      return centerline(v) + scale(v) * u;
   }

   double Up() const override { return up; }

   double level(double x, double y) const
   {
      return square((x - centerline(y)) / scale(y)) + square(y);
   }

   double operator()(const std::vector<double> &point) const override
   {
      ++calls;
      return level(point[0], point[1]);
   }
};

double unit(std::mt19937_64 &generator)
{
   return static_cast<double>(generator() >> 11) * 0x1p-53;
}

double between(std::mt19937_64 &generator, double low, double high)
{
   return low + (high - low) * unit(generator);
}

} // namespace

int main(int argc, char **argv)
{
   const int count = argc > 1 ? std::stoi(argv[1]) : 8192;
   const int selected = argc > 2 ? std::stoi(argv[2]) : -1;
   const int log = argc > 3 ? std::stoi(argv[3]) : -1;
   MnPrint::SetGlobalLevel(log);
   std::mt19937_64 generator(863471);
   std::cout << std::setprecision(17);
   std::cout << "id family amplitude center width tilt spread up x0 y0 request strategy "
                "fit min size minos_x minos_y reported actual above below nonfinite worst points\n";

   for (int id = 0; id < count; ++id) {
      WarpedSurface f;
      f.family = id % 3;
      f.amplitude = std::exp(between(generator, -1.5, 2.4));
      f.center = between(generator, -0.9, 0.9);
      f.width = std::exp(between(generator, -2.7, 0.1));
      f.tilt = between(generator, -0.5, 0.5);
      f.spread = between(generator, -1.4, 1.4);
      f.up = std::exp(between(generator, -0.7, 0.7));
      const double u0 = between(generator, -0.6, 0.6);
      const double y0 = between(generator, -0.6, 0.6);
      const double x0 = f.x(u0, y0);
      const unsigned request = 8 + 8 * ((id / 3) % 3);
      const unsigned strategy = (id / 9) % 3;
      if (selected >= 0 && selected != id)
         continue;

      MnUserParameterState state;
      state.Add("x", x0, 0.1);
      state.Add("y", y0, 0.1);
      const auto min = MnMigrad(f, state, MnStrategy{strategy})(0, 0.01);
      const bool fit = min.IsValid() && min.HasCovariance();
      std::cout << id << ' ' << f.family << ' ' << f.amplitude << ' ' << f.center << ' '
                << f.width << ' ' << f.tilt << ' ' << f.spread << ' ' << f.up << ' '
                << x0 << ' ' << y0 << ' ' << request << ' ' << strategy << ' '
                << fit << ' ' << min.Fval();
      if (!fit) {
         std::cout << " 0 0 0 0 0 0 0 0 nan\n";
         continue;
      }

      const auto before = f.calls;
      const auto contour = MnContours(f, min, MnStrategy{strategy}).Contour(0, 1, request);
      unsigned above = 0;
      unsigned below = 0;
      unsigned nonfinite = 0;
      double worst = 0.;
      for (auto [x, y] : contour()) {
         const double residual = f.level(x, y) / f.up - 1.;
         if (!std::isfinite(residual)) {
            ++nonfinite;
            worst = std::numeric_limits<double>::infinity();
            continue;
         }
         above += residual > 0.01;
         below += residual < -0.01;
         worst = std::max(worst, std::abs(residual));
      }
      std::cout << ' ' << contour().size() << ' ' << contour.XMinosError().IsValid() << ' '
                << contour.YMinosError().IsValid() << ' ' << contour.NFcn() << ' '
                << f.calls - before << ' ' << above << ' ' << below << ' ' << nonfinite << ' ' << worst;
      for (auto [x, y] : contour())
         std::cout << ' ' << x << ',' << y << ',' << (f.level(x, y) / f.up - 1.);
      std::cout << '\n';
   }
}
