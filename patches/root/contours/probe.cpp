#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnUserParameters.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Shape
{
   std::string name;
   bool nuisance = true;
   double x0 = 0, y0 = 0, sx = 1, sy = 1, rho = 0, offset = 0, up = 1;
   double box = 0, bend = 0;
};

struct Quadratic : FCNBase
{
   Shape s;
   mutable std::vector<std::pair<double, double>> trials;
   explicit Quadratic(Shape problem) : s(problem) {}
   double Up() const override { return s.up; }
   double Profile(double x, double y) const
   {
      double dy = y - s.rho * x - s.bend * x * x;
      return x * x + dy * dy / (1 - s.rho * s.rho);
   }
   double operator()(const std::vector<double> &p) const override
   {
      double x = (p[0] - s.x0) / s.sx, y = (p[1] - s.y0) / s.sy;
      trials.emplace_back(x, y);
      double dz = s.nuisance ? p[2] - x + 2 * y : 0;
      return s.offset + s.up * (Profile(x, y) + dz * dz);
   }
};

void check(const Shape &s, unsigned n)
{
   Quadratic f(s);
   MnUserParameters p;
   p.Add("x", s.x0, .1 * s.sx);
   p.Add("y", s.y0, .1 * s.sy);
   if (s.nuisance)
      p.Add("z", 0., .1);
   if (s.box)
   {
      p.SetLimits(0, -s.box, s.box);
      p.SetLimits(1, -s.box, s.box);
   }
   auto minimum = MnMigrad(f, p)();
   if (!minimum.IsValid())
      throw std::runtime_error(s.name);
   f.trials.clear();
   auto contour = MnContours(f, minimum).Contour(0, 1, n);
   unsigned bad = 0, untried = 0, baduntried = 0, infeasible = 0;
   double worst = 0, area = 0;
   for (unsigned i = 0; i < contour().size(); i++)
   {
      auto [u, v] = contour()[i];
      const double x = (u - s.x0) / s.sx, y = (v - s.y0) / s.sy;
      auto [un, vn] = contour()[(i + 1) % contour().size()];
      area += .5 * (x * (vn - s.y0) / s.sy - y * (un - s.x0) / s.sx);
      const double error = std::abs(f.Profile(x, y) - 1);
      if (!std::isfinite(error))
         throw std::runtime_error("non-finite point");
      const bool missed = std::none_of(f.trials.begin(), f.trials.end(),
                                       [&](auto q) { return std::hypot(x - q.first, y - q.second) < 1e-10; });
      bad += (error > .01);
      untried += missed;
      baduntried += missed && error > .01;
      infeasible += s.box && (std::abs(x) > s.box || std::abs(y) > s.box);
      worst = std::max(worst, error);
   }
   std::cout << s.name << ' ' << n << ' ' << contour().size() << ' ' << bad << ' ' << std::setprecision(7)
             << worst << ' ' << f.trials.size() << ' ' << contour.NFcn() << ' ' << untried << ' '
             << baduntried << ' ' << infeasible << ' ' << area << '\n';
}

int main()
{
   Shape shapes[] = {{"circle"},
                     {"twoD", false},
                     {"shift", true, 3.5, -7, .6, 3, .6},
                     {"scales", true, 0, 0, .2, 5, .9},
                     {"offset", true, 1, -1, 1, 1, 0, 10000, 2.3},
                     {"ellipse", true, 0, 0, 1, 1, .6},
                     {"narrow", true, 0, 0, 1, 1, .95},
                     {"bounded", true, 0, 0, 1, 1, 0, 0, 1, 1.2},
                     {"clipped", true, 0, 0, 1, 1, 0, 0, 1, .8},
                     {"no_level", true, 0, 0, 1, 1, 0, 0, 1, .25},
                     {"curved", true, 0, 0, 1, 1, 0, 0, 1, 0, .5}};
   std::cout << "case n got bad worst calls reported untried bad_untried outside area\n";
   for (const auto &s : shapes)
      check(s, 64);
   for (unsigned n : {8, 16, 32, 128, 256})
      check(shapes[0], n);
   check(shapes[8], 128);
   for (const auto &s : shapes)
      check(s, 100); // Default size in iminuit.

   // A deterministic grid. Leave z out to isolate the geometry from refits.
   for (double sx : {1., .1, .01, .001, 10., 100., 1000.})
      for (double rho : {0., .6, .9, .95, .99, .999})
         for (double bend : {0., .05, .2, .5})
            for (unsigned n : {8, 32, 64, 128})
               check({"free_" + std::to_string(sx) + "_" + std::to_string(rho) + "_" + std::to_string(bend),
                      false, 0, 0, sx, 1, rho, 0, 1, 0, bend},
                     n);

   for (double box : {.1,  .5,  .707, .71, .72,   .74,   .75,  .78,  .8,  .82, .85, .9, .95, .97,
                      .98, .99, .999, 1.,  1.001, 1.005, 1.01, 1.05, 1.1, 1.3, 1.5, 2., 4.,  10.})
      for (double rho : {0., .6, .9})
         for (unsigned n : {8, 32, 64, 128})
            check(
                {"box_" + std::to_string(box) + "_" + std::to_string(rho), false, 0, 0, 1, 1, rho, 0, 1, box},
                n);
}
