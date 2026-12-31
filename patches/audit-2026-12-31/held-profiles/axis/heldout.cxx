#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;
using Point = std::array<double, 2>;

double square(double value)
{
   return value * value;
}

struct Surface final : FCNBase {
   int shape = 0;
   double bend = 0., width = 1., center = 0., flat = 0.;
   double cosine = 1., sine = 0.;
   Point unit{1., 1.};
   double offset = 0.;
   bool rounded = false;
   mutable unsigned calls = 0;

   double shear(double u) const
   {
      switch (shape) {
      case 0:
         return bend * square(u);
      case 1:
         return bend * u * u * u;
      case 2:
         return bend * (std::sqrt(width * width + square(u - center)) - std::sqrt(width * width + center * center));
      case 3:
         return bend * (std::cos(width * (u - center)) - std::cos(width * center));
      default:
         return bend * u * u / (width * width + square(u - center));
      }
   }

   Point coordinates(double x, double y) const
   {
      const auto a = x / unit[0];
      const auto b = y / unit[1];
      const auto u = cosine * a + sine * b;
      return {u, -sine * a + cosine * b - shear(u)};
   }

   Point external(double u, double v) const
   {
      const auto warped = v + shear(u);
      return {(cosine * u - sine * warped) * unit[0], (sine * u + cosine * warped) * unit[1]};
   }

   double value(double x, double y) const
   {
      const auto [u, v] = coordinates(x, y);
      const auto q = square(u) + square(v);
      const auto f = offset + q * (1. + flat * q * (q - 3.));
      return rounded ? static_cast<float>(f) : f;
   }

   double operator()(const std::vector<double> &point) const override
   {
      ++calls;
      return value(point[0], point[1]);
   }

   double Up() const override { return 1. - 2. * flat; }
};

double draw(std::mt19937_64 &generator, double low, double high)
{
   const double unit = static_cast<double>(generator() >> 11) * 0x1p-53;
   return low + (high - low) * unit;
}

struct Geometry {
   double radius = 0., reverse = 0., gap = 0., winding = 0.;
   unsigned duplicates = 0;
};

Geometry geometry(const Surface &surface, const std::vector<std::pair<double, double>> &points)
{
   Geometry g;
   const double turn = 2. * std::acos(-1.);
   std::vector<double> angles;
   std::vector<Point> internal;
   for (auto [x, y] : points) {
      const auto [u, v] = surface.coordinates(x, y);
      g.radius = std::max(g.radius, std::abs(std::hypot(u, v) - 1.));
      angles.push_back(std::atan2(v, u));
      internal.push_back({u, v});
   }
   for (unsigned i = 0; i < angles.size(); ++i) {
      const unsigned j = (i + 1) % angles.size();
      const double step = std::remainder(angles[j] - angles[i], turn);
      g.winding += step;
      g.reverse += std::max(0., -step);
      g.duplicates += std::hypot(internal[i][0] - internal[j][0], internal[i][1] - internal[j][1]) < 1e-8;
   }
   if (!angles.empty()) {
      std::sort(angles.begin(), angles.end());
      g.gap = angles.front() + turn - angles.back();
      for (unsigned i = 1; i < angles.size(); ++i)
         g.gap = std::max(g.gap, angles[i] - angles[i - 1]);
   }
   g.reverse /= turn;
   g.winding /= turn;
   g.gap /= turn;
   return g;
}

int main(int argc, char **argv)
{
   const int count = argc > 1 ? std::stoi(argv[1]) : 16384;
   const int selected = argc > 2 ? std::stoi(argv[2]) : -1;
   MnPrint::SetGlobalLevel(argc > 3 ? std::stoi(argv[3]) : -1);
   std::mt19937_64 rng(71760119);
   std::cout << std::setprecision(17);
   std::cout << "id shape bend width centre angle flat ux uy offset round precision mode "
                "x0 y0 xstep ystep lx hx ly hy count strategy fit min fitcalls "
                "points mx my calls actual worst abs radius reversed gap winding dup range\n";
   for (int id = 0; id < count; ++id) {
      Surface f;
      f.shape = id % 5;
      const unsigned mode = (id / 5) % 12;
      f.bend = draw(rng, 0.02, 4.) * (id % 2 ? 1. : -1.);
      f.width = f.shape == 3 ? draw(rng, 0.5, 6.) : draw(rng, 0.15, 1.);
      f.center = draw(rng, -0.5, 0.5);
      const double angle = mode == 0 ? 0. : draw(rng, -1.55, 1.55);
      f.cosine = std::cos(angle);
      f.sine = std::sin(angle);
      if (mode == 3 || mode == 6 || mode == 9 || mode == 11)
         f.flat = draw(rng, 0.245, 0.333);
      if (mode == 4 || mode == 5 || mode == 8 || mode == 10 || mode == 11)
         f.unit = {std::exp(draw(rng, -1.4, 1.4)), std::exp(draw(rng, -9.2, 9.2))};
      if (mode == 6 || mode == 7 || mode == 8) {
         f.offset = mode == 8 ? 1024. : 32768.;
         f.rounded = mode != 7;
      }
      const double precision = f.rounded ? 1e-7 : (mode == 7 || mode == 11 ? 1e-10 : 0.);
      const double infinity = std::numeric_limits<double>::infinity();
      Point lower{-infinity, -infinity}, upper{infinity, infinity};
      if (mode == 2 || mode == 5 || mode == 9 || mode == 11) {
         const unsigned axis = (id / 120) % 2;
         // Bounds can cut the unit contour or lie outside it.
         lower[axis] = -f.unit[axis] * draw(rng, 0.55, 1.7);
         upper[axis] = f.unit[axis] * draw(rng, 0.55, 1.7);
      }
      const double uStart = draw(rng, -0.27, 0.27);
      const double vStart = draw(rng, -0.27, 0.27);
      auto start = f.external(uStart, vStart);
      if ((id / 60) % 4 == 0)
         start = {0., 0.};
      const double step = id % 2 ? 0.125 : 0.1;
      const unsigned request = 8 + 4 * ((id / 240) % 4);
      const unsigned strategy = (id / 960) % 3;
      if (selected >= 0 && selected != id)
         continue;
      MnUserParameterState state;
      for (unsigned axis = 0; axis < 2; ++axis) {
         const auto name = axis == 0 ? "x" : "y";
         if (std::isfinite(lower[axis])) {
            start[axis] = std::clamp(start[axis], lower[axis] * .8, upper[axis] * .8);
            state.Add(name, start[axis], f.unit[axis] * step, lower[axis], upper[axis]);
         } else {
            state.Add(name, start[axis], f.unit[axis] * step);
         }
      }
      if (precision != 0.)
         state.SetPrecision(precision);
      const auto fitted = MnMigrad(f, state, MnStrategy{strategy})(0, 0.01);
      const bool valid = fitted.IsValid() && fitted.HasCovariance();
      std::cout << id << ' ' << f.shape << ' ' << f.bend << ' ' << f.width << ' ' << f.center << ' '
                << angle << ' ' << f.flat << ' ' << f.unit[0] << ' ' << f.unit[1] << ' ' << f.offset << ' '
                << f.rounded << ' ' << precision << ' ' << mode << ' ' << start[0] << ' ' << start[1] << ' '
                << f.unit[0] * step << ' ' << f.unit[1] * step << ' ' << lower[0] << ' ' << upper[0] << ' '
                << lower[1] << ' ' << upper[1] << ' ' << request << ' ' << strategy << ' ' << valid << ' '
                << fitted.Fval() - f.offset << ' ' << f.calls;
      if (!valid) {
         std::cout << " 0 0 0 0 0 nan nan nan nan nan nan 0 0\n";
         continue;
      }

      const auto before = f.calls;
      const auto contour = MnContours(f, fitted, MnStrategy{strategy}).Contour(0, 1, request);
      const auto actual = f.calls - before;
      double worst = 0., exact = 0.;
      unsigned range = 0;
      for (auto [x, y] : contour()) {
         const double value = f.value(x, y);
         const double error = (value - fitted.Fval()) / f.Up() - 1.;
         const double trueError = (value - f.offset) / f.Up() - 1.;
         if (std::abs(error) > std::abs(worst))
            worst = error;
         if (std::abs(trueError) > std::abs(exact))
            exact = trueError;
         if (!std::isfinite(error))
            worst = infinity;
         range += x < lower[0] || x > upper[0] || y < lower[1] || y > upper[1];
         if (selected == id)
            std::cerr << std::setprecision(17) << x << " " << y << " " << error << " " << trueError << '\n';
      }
      const auto g = geometry(f, contour());
      std::cout << ' ' << contour().size() << ' ' << contour.XMinosError().IsValid() << ' '
                << contour.YMinosError().IsValid() << ' ' << contour.NFcn() << ' ' << actual << ' '
                << worst << ' ' << exact << ' ' << g.radius << ' ' << g.reverse << ' '
                << g.gap << ' ' << g.winding << ' ' << g.duplicates << ' ' << range << '\n';
   }
}
