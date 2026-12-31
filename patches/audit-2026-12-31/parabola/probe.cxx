#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnFcn.h"
#include "Minuit2/MnFunctionCross.h"
#include "Minuit2/MnLineSearch.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnParabolaFactory.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <string_view>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

constexpr double NaN = std::numeric_limits<double>::quiet_NaN();

void Interpolation()
{
   unsigned id = 0;
   // The ordinates come from 16*x*x - 6*x in normalized units.
   for (double offset : {0., 0x1p44, -0x1p44, 0x1p50, -0x1p50}) {
      for (int exponent : {-500, -250, 0, 250, 500, 530}) {
         const double unit = std::ldexp(1., exponent);
         for (double origin : {0., 1., 0x1p40}) {
            const std::array<MnPoint, 3> samples{{
               {(origin + 0.125) * unit, offset - 0.5},
               {origin * unit, offset},
               {(origin + 0.375) * unit, offset},
            }};
            std::array<unsigned, 3> order{{0, 1, 2}};
            do {
               const auto parabola = MnParabolaFactory{}(samples[order[0]], samples[order[1]], samples[order[2]]);
               std::cout << id++ << ' ' << offset << ' ' << exponent << ' ' << origin << ' ' << order[0] << order[1]
                         << order[2] << ' ' << std::ldexp(parabola.A(), 2 * exponent) << ' '
                         << std::ldexp(parabola.B(), exponent) << ' ' << parabola.C() << ' '
                         << parabola.Min() / unit - origin << ' ' << parabola.Y(samples[0].X()) - samples[0].Y()
                         << '\n';
            } while (std::next_permutation(order.begin(), order.end()));
         }
      }
   }
}

void OrdinateRange()
{
   const double a = 0x1p1017;
   const double b = 0x1.8p1023;
   const auto point = [=](double x) { return MnPoint(x, x * (a * x + b)); };
   const std::array<MnPoint, 3> samples{{point(-0.75), point(0.75), point(0.)}};
   std::array<unsigned, 3> order{{0, 1, 2}};
   do {
      const auto parabola = MnParabolaFactory{}(samples[order[0]], samples[order[1]], samples[order[2]]);
      std::cout << order[0] << order[1] << order[2] << ' ' << parabola.A() / a << ' ' << parabola.B() / b
                << ' ' << parabola.C() << ' ' << parabola.Min() << '\n';
   } while (std::next_permutation(order.begin(), order.end()));
}

struct Polynomial {
   double cubic = 0.;
   double quartic = 0.;

   double Value(double x) const { return x * x * (1. + x * (cubic + x * quartic)); }
   double Gradient(double x) const { return x * (2. + x * (3. * cubic + 4. * quartic * x)); }
   double Hessian(double x) const { return 2. + x * (6. * cubic + 12. * quartic * x); }

   // The polynomial is monotone out from zero on each side for the tested coefficients.
   double Root(int sign) const
   {
      double lower = 0.;
      double upper = 2.;
      for (unsigned i = 0; i < 53; ++i) {
         const double mid = (lower + upper) / 2.;
         if (Value(sign * mid) < 1.)
            lower = mid;
         else
            upper = mid;
      }
      return sign * (lower + upper) / 2.;
   }
};

struct Line : FCNBase {
   Polynomial polynomial;
   double unit = 1.;
   double offset = 0.;
   double minimum = 0.;
   double weight = 1.;
   mutable std::vector<double> trials;

   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      const double x = p[0] / unit;
      trials.push_back(x);
      return offset + weight * polynomial.Value(x - minimum);
   }
};

void LineSearch()
{
   unsigned id = 0;
   for (double offset : {0., 0x1p32, 0x1p44, -0x1p44, 0x1p48, 0x1p50, -0x1p50}) {
      for (int exponent : {-500, 0, 500}) {
         for (double minimum : {0.1875, 0.3125, 0.6875, 1.375, 4.5}) {
            for (double quartic : {0., 0.25, 2., 8., 32.}) {
               for (double cubic : {-0.25, 0., 0.25}) {
                  if (quartic == 0. && cubic != 0.)
                     continue;
                  for (double weight : {1., 32.}) {
                     Line line;
                     line.polynomial = {cubic, quartic};
                     line.unit = std::ldexp(1., exponent);
                     line.offset = offset;
                     line.minimum = minimum;
                     line.weight = weight;
                     const MnAlgebraicVector origin(1);
                     MnAlgebraicVector direction(1);
                     direction(0) = line.unit;
                     const MinimumParameters start(origin, line({0.}));
                     const double slope = line.weight * line.polynomial.Gradient(-minimum);
                     const MnFcn evaluator(line);
                     const auto point = MnLineSearch{}(evaluator, start, direction, slope, MnMachinePrecision{});
                     const double error = point.X() - minimum;
                     std::cout << id++ << ' ' << offset << ' ' << exponent << ' ' << minimum << ' ' << quartic << ' '
                               << cubic << ' ' << weight << ' ' << point.X() << ' ' << error << ' '
                               << weight * line.polynomial.Value(error) << ' ' << evaluator.NumOfCalls();
                     for (double x : line.trials)
                        std::cout << ' ' << x;
                     std::cout << '\n';
                  }
               }
            }
         }
      }
   }
}

struct Surface : FCNBase {
   std::array<Polynomial, 2> polynomial;
   std::array<double, 3> unit;
   double offset = 0.;
   double bend = 0.;
   double weight = 1.;
   mutable unsigned calls = 0;

   std::array<double, 3> Coordinates(const std::vector<double> &p) const
   {
      return {p[0] / unit[0], p[1] / unit[1], p[2] / unit[2]};
   }
   double Profile(double x, double y) const { return polynomial[0].Value(x) + polynomial[1].Value(y); }
   double Nuisance(double x, double y, double z) const { return z - 0.5 * x + 0.25 * y - bend * x * x; }
   double Loss(double x, double y, double z) const
   {
      const double residual = Nuisance(x, y, z);
      return Profile(x, y) + residual * residual;
   }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      auto [x, y, z] = Coordinates(p);
      return offset + weight * Loss(x, y, z);
   }
   double Up() const override { return weight; }
   bool HasGradient() const override { return true; }
   bool HasHessian() const override { return true; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      auto [x, y, z] = Coordinates(p);
      const double residual = Nuisance(x, y, z);
      const double dx = -0.5 - 2. * bend * x;
      return {weight * (polynomial[0].Gradient(x) + 2. * residual * dx) / unit[0],
              weight * (polynomial[1].Gradient(y) + 0.5 * residual) / unit[1], 2. * weight * residual / unit[2]};
   }
   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      auto [x, y, z] = Coordinates(p);
      const double residual = Nuisance(x, y, z);
      const std::array<double, 3> jacobian{{-0.5 - 2. * bend * x, 0.25, 1.}};
      std::vector<double> result(9);
      for (unsigned i = 0; i < 3; ++i) {
         for (unsigned j = 0; j < 3; ++j)
            result[3 * i + j] = 2. * jacobian[i] * jacobian[j];
      }
      result[0] += polynomial[0].Hessian(x) - 4. * bend * residual;
      result[4] += polynomial[1].Hessian(y);
      for (unsigned i = 0; i < 3; ++i) {
         for (unsigned j = 0; j < 3; ++j)
            result[3 * i + j] *= weight / unit[i] / unit[j];
      }
      return result;
   }
};

FunctionMinimum KnownMinimum(const Surface &surface, const MnUserParameterState &state)
{
   // Invert the triangular change of coordinates at zero.
   const double inverse[3][3]{{1., 0., 0.5}, {0., 1., -0.25}, {0.5, -0.25, 1.3125}};
   MnAlgebraicSymMatrix hessianInverse(3);
   for (unsigned i = 0; i < 3; ++i) {
      for (unsigned j = 0; j <= i; ++j)
         hessianInverse(i, j) = inverse[i][j] * surface.unit[i] * surface.unit[j] / (2. * surface.weight);
   }
   const MnAlgebraicVector zero(3);
   const MinimumState atZero(MinimumParameters(zero, surface.offset), MinimumError(hessianInverse, 0.),
                             FunctionGradient(zero), 0., 0);
   const MinimumSeed seed(atZero, state.Trafo());
   return {seed, std::span<const MinimumState>(&atZero, 1), surface.Up()};
}

void FitAndProfile()
{
   unsigned id = 0;
   for (double offset : {0., 0x1p20, 0x1p32, 0x1p40, 0x1p44, -0x1p44, 0x1p48, 0x1p50, -0x1p50}) {
      for (double weight : {1., 32.}) {
         for (int exponent : {-100, -16, 0, 16, 100}) {
            for (double quartic : {0., 0.25, 2., 8.}) {
               for (double bend : {0., 0.5}) {
                  Surface surface;
                  surface.polynomial = {{{quartic > 0. ? 0.25 : 0., quartic},
                                         {quartic > 0. ? -0.125 : 0., quartic / 2.}}};
                  surface.unit = {{std::ldexp(1., exponent), std::ldexp(1., -exponent), 1.}};
                  surface.offset = offset;
                  surface.bend = bend;
                  surface.weight = weight;
                  MnUserParameterState parameters;
                  parameters.Add("x", 0.875 * surface.unit[0], 0.25 * surface.unit[0]);
                  parameters.Add("y", -0.75 * surface.unit[1], 0.25 * surface.unit[1]);
                  parameters.Add("z", 0.625, 0.25);
                  const MnStrategy strategy{1};
                  const auto fit = MnMigrad(surface, parameters, strategy)(0, 0.01);
                  const auto fval = fit.HasValidParameters()
                                       ? surface.Loss(fit.UserState().Value(0) / surface.unit[0],
                                                      fit.UserState().Value(1) / surface.unit[1],
                                                      fit.UserState().Value(2))
                                       : NaN;

                  auto profile = [&](const FunctionMinimum &minimum, bool supplied) {
                     unsigned before = surface.calls;
                     const auto minos = MnMinos(surface, minimum, strategy).Minos(0, 0, 0.01);
                     const double lower = (minimum.UserState().Value(0) + minos.Lower()) / surface.unit[0];
                     const double upper = (minimum.UserState().Value(0) + minos.Upper()) / surface.unit[0];
                     const unsigned minosCalls = surface.calls - before;
                     before = surface.calls;
                     const auto contour = MnContours(surface, minimum, strategy).Contour(0, 1, 20);
                     unsigned misses = 0;
                     double worst = 0.;
                     for (auto [x, y] : contour()) {
                        const double error = std::abs(surface.Profile(x / surface.unit[0], y / surface.unit[1]) - 1.);
                        misses += !(error <= 0.02);
                        worst = std::max(worst, error);
                     }
                     std::cout << id << ' ' << offset << ' ' << weight << ' ' << exponent << ' ' << quartic << ' '
                               << bend << ' ' << supplied << ' ' << fit.IsValid() << ' ' << fit.NFcn() << ' ' << fval
                               << ' ' << minos.LowerValid() << ' ' << minos.UpperValid() << ' '
                               << lower - surface.polynomial[0].Root(-1) << ' '
                               << upper - surface.polynomial[0].Root(1) << ' ' << minosCalls << ' ' << contour().size()
                               << ' ' << misses << ' ' << worst << ' ' << surface.calls - before << '\n';
                  };
                  profile(KnownMinimum(surface, parameters), true);
                  if (fit.IsValid() && fit.HasCovariance())
                     profile(fit, false);
                  ++id;
               }
            }
         }
      }
   }
}

struct Huber : FCNBase {
   double offset;
   double width;
   double up;

   double Up() const override { return up; }
   double Loss(double x) const
   {
      x = std::abs(x);
      return x <= width ? x * x : (2. * x - width) * width;
   }
   double operator()(const std::vector<double> &p) const override { return offset + Loss(p[0]); }
};

void HuberCrossings(int selected)
{
   unsigned id = 0;
   for (double offset : {0., 0x1p20, 0x1p32, 0x1p40, 0x1p44, 0x1p48, 0x1p50, -0x1p48}) {
      for (double width : {0.0625, 0.25, 0.5, 1.}) {
         for (double up : {0.25, 1., 2., 4.}) {
            Huber huber;
            huber.offset = offset;
            huber.width = width;
            huber.up = up;
            const double root = up <= width * width ? std::sqrt(up) : 0.5 * (up / width + width);
            for (unsigned i = 1; i <= 128; ++i) {
               for (unsigned j = 1; j <= 48; ++j) {
                  const unsigned caseId = id++;
                  if (selected >= 0 && caseId != static_cast<unsigned>(selected))
                     continue;
                  const double mid = i / 64. * root;
                  const double step = j / 24. * root;
                  MnUserParameterState state;
                  state.Add("x", mid, step);
                  state.Fix(0);
                  const MnStrategy strategy{1};
                  const unsigned par = 0;
                  const auto cross = MnFunctionCross(huber, state, offset, strategy)(
                     std::span<const unsigned>(&par, 1), std::span<const double>(&mid, 1),
                     std::span<const double>(&step, 1), 0.01, 100);
                  const double x = mid + cross.Value() * step;
                  std::cout << caseId << ' ' << offset << ' ' << width << ' ' << up << ' ' << mid << ' ' << step << ' '
                            << cross.IsValid() << ' ' << cross.NFcn() << ' ' << x << ' ' << (huber.Loss(x) - up) / up
                            << '\n';
               }
            }
         }
      }
   }
}

} // namespace

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(argc > 3 ? std::stoi(argv[3]) : -1);
   std::cout << std::setprecision(17);
   const std::string_view mode = argc > 1 ? argv[1] : "";
   if (mode == "interpolate")
      Interpolation();
   else if (mode == "ordinate-range")
      OrdinateRange();
   else if (mode == "line")
      LineSearch();
   else if (mode == "fit")
      FitAndProfile();
   else if (mode == "huber")
      HuberCrossings(argc > 2 ? std::stoi(argv[2]) : -1);
   else
      return 2;
}
