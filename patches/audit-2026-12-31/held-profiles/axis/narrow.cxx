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

using namespace ROOT::Minuit2;

struct Banana final : FCNBase {
   double cosine, sine, bend;
   mutable unsigned calls = 0;

   Banana(double angle, double coefficient)
      : cosine(std::cos(angle)), sine(std::sin(angle)), bend(coefficient)
   {
   }

   double value(double x, double y) const
   {
      const auto u = cosine * x + sine * y;
      const auto v = -sine * x + cosine * y + bend * u * u;
      return u * u + v * v;
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return value(p[0], p[1]);
   }

   double Up() const override { return 1.; }
};

void test(double angle, double bend, double lower, double upper, unsigned request, bool print)
{
   Banana fcn(angle, bend);
   MnUserParameterState state;
   state.Add("x", 0., 0.1, lower, upper);
   state.Add("y", 0., 0.1);
   const auto minimum = MnMigrad(fcn, state)(0, 0.01);
   const auto before = fcn.calls;
   const auto contour = MnContours(fcn, minimum).Contour(0, 1, request);
   const auto actual = fcn.calls - before;
   double worst = 0.;
   for (auto [x, y] : contour()) {
      const double error = fcn.value(x, y) - minimum.Fval() - fcn.Up();
      worst = std::max(worst, std::abs(error));
      if (print)
         std::cerr << std::setprecision(17) << x << ' ' << y << ' ' << error << '\n';
   }
   std::cout << angle << ' ' << bend << ' ' << lower << ' ' << upper << ' ' << request
             << ' ' << contour().size() << ' ' << worst << ' ' << contour.NFcn() << ' ' << actual
             << ' ' << minimum.Fval() << ' ' << contour.XMinosError().IsValid() << ' '
             << contour.YMinosError().IsValid() << '\n';
}

int main(int argc, char **argv)
{
   std::cout << std::setprecision(17);
   MnPrint::SetGlobalLevel(argc > 6 ? std::stoi(argv[6]) : -1);
   if (argc > 4) {
      test(std::stod(argv[1]), std::stod(argv[2]), std::stod(argv[3]), std::stod(argv[4]),
           argc > 5 ? std::stoi(argv[5]) : 12, true);
      return 0;
   }
   for (unsigned a = 0; a <= 60; ++a)
      for (unsigned b = 0; b <= 80; ++b)
         for (unsigned l = 0; l <= 24; ++l)
            test(-1.42 + a * 0.001, 3.4 + b * 0.01, -1.2 + l * 0.01, 1., 12, false);
}
