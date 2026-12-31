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
#include <random>

using namespace ROOT::Minuit2;

struct Surface : FCNBase {
   int shape = 0;
   double c = 1.;
   double rotation = 0.;
   double offset = 0.;
   double up = 1.;
   mutable unsigned calls = 0;

   double Up() const override { return up; }
   double Value(double x, double y) const
   {
      const double u = x * std::cos(rotation) + y * std::sin(rotation);
      const double v = -x * std::sin(rotation) + y * std::cos(rotation);
      double middle = c * u * u;
      if (shape == 1)
         middle = c * std::sin(u);
      if (shape == 2)
         middle = c * (u * u * u - u);
      if (shape == 3)
         middle = c * std::sin(5 * u);
      if (shape == 4)
         middle = c * u;
      const double q = v - middle;
      return offset + u * u + q * q;
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return Value(p[0], p[1]);
   }
};

int main(int argc, char **argv)
{
   const int selected = argc > 1 ? std::stoi(argv[1]) : -1;
   MnPrint::SetGlobalLevel(argc > 2 ? std::stoi(argv[2]) : -1);
   std::mt19937_64 random(0x5D7570);
   std::uniform_real_distribution<double> centered(-1, 1);
   std::cout << std::setprecision(17);
   std::cout << "id shape bound c angle offset up x0 y0 request strategy size fit min reported actual"
                " bad worst outside coords\n";
   for (int id = 0; id < 6000; ++id) {
      Surface f;
      f.shape = id % 5;
      const int bound = (id / 5) % 4;
      f.c = std::pow(10., centered(random) * 1.5);
      f.rotation = id % 7 == 0 ? 0. : centered(random) * 1.6;
      f.offset = id % 11 == 0 ? 0. : std::pow(10., centered(random) * 8);
      f.up = std::pow(10., centered(random));
      const double x0 = centered(random) * 1.5;
      const double y0 = centered(random) * 1.5;
      const double xlo = -std::pow(10., centered(random));
      const double xhi = std::pow(10., centered(random));
      const double ylo = -std::pow(10., centered(random));
      const double yhi = std::pow(10., centered(random));
      const unsigned request = 8 + id % 16;
      const unsigned strategy = (id / 20) % 3;
      if (selected >= 0 && selected != id)
         continue;
      MnUserParameterState state;
      state.Add("x", x0, 0.1);
      state.Add("y", y0, 0.1);
      if (bound & 1)
         state.SetLimits(0, xlo, xhi);
      if (bound & 2)
         state.SetLimits(1, ylo, yhi);
      const auto min = MnMigrad(f, state, MnStrategy{strategy})(0, 0.01);
      const auto before = f.calls;
      std::cout << id << ' ' << f.shape << ' ' << bound << ' ' << f.c << ' ' << f.rotation << ' ' << f.offset << ' '
                << f.up << ' ' << x0 << ' ' << y0 << ' ' << request << ' ' << strategy;
      if (!min.IsValid() || !min.HasCovariance()) {
         std::cout << " 0 0 " << min.Fval() - f.offset << " 0 0 0 0 0\n";
         continue;
      }
      const auto contour = MnContours(f, min, MnStrategy{strategy}).Contour(0, 1, request);
      unsigned bad = 0;
      unsigned outside = 0;
      double worst = 0.;
      for (auto [x, y] : contour()) {
         const double error = std::abs((f.Value(x, y) - f.offset) / f.up - 1);
         bad += !(error <= 0.02);
         worst = std::max(worst, error);
         outside += !std::isfinite(x) || !std::isfinite(y) ||
                    ((bound & 1) && (x < xlo - 1e-12 || x > xhi + 1e-12)) ||
                    ((bound & 2) && (y < ylo - 1e-12 || y > yhi + 1e-12));
      }
      std::cout << ' ' << contour().size() << " 1 " << min.Fval() - f.offset << ' ' << contour.NFcn() << ' '
                << f.calls - before << ' ' << bad << ' ' << worst << ' ' << outside;
      for (auto [x, y] : contour())
         std::cout << ' ' << x << ',' << y;
      std::cout << '\n';
   }
}
