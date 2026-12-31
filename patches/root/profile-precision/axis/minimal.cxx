#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <iostream>
#include <string_view>
#include <vector>

using namespace ROOT::Minuit2;

namespace {
double Cost(double x, double y)
{
   const double u = y + 0.8 * x;
   const double square = u * u;
   const double weight = 0.5 + u / (1. + square);
   return x * x + 0.2 * (square - 1.) * (square - 1.) + (0.1 - 0.875 * x * x) * weight;
}

struct Objective : FCNBase {
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &point) const override
   {
      return Cost(point[0], point[1]);
   }
};
}

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   Objective objective;
   MnUserParameterState state;
   state.Add("x", 0., 0.1);
   state.Add("y", -1., 0.1);
   const auto minimum = MnMigrad(objective, state)();
   if (!minimum.IsValid())
      return 1;
   const auto contour = MnContours(objective, minimum, 1).Contour(0, 1, 8);
   double lowest = 1.;
   std::cout.precision(12);
   for (auto [x, y] : contour()) {
      const double rise = Cost(x, y) - minimum.Fval();
      lowest = std::min(lowest, rise);
      std::cout << x << ' ' << y << ' ' << rise << '\n';
   }
   std::cout << "points " << contour().size() << " calls " << contour.NFcn() << '\n';
   if (argc == 2 && std::string_view(argv[1]) == "empty")
      return contour().empty() ? 0 : 1;
   return contour().size() == 8 && lowest < 0.23 ? 0 : 1;
}
