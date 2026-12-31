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
#include <vector>

using namespace ROOT::Minuit2;

struct Banana final : FCNBase {
   double bend = 3.5;
   mutable unsigned calls = 0;

   double value(double x, double y) const
   {
      const double c = std::cos(-1.39);
      const double s = std::sin(-1.39);
      const double u = c * x + s * y;
      const double v = -s * x + c * y + bend * u * u;
      return u * u + v * v;
   }

   double operator()(const std::vector<double> &point) const override
   {
      ++calls;
      return value(point[0], point[1]);
   }

   double Up() const override { return 1.; }
};

int main(int argc, char **argv)
{
   Banana fcn;
   if (argc > 1)
      fcn.bend = std::stod(argv[1]);
   MnPrint::SetGlobalLevel(argc > 2 ? std::stoi(argv[2]) : -1);
   MnUserParameterState state;
   state.Add("x", 0., 0.1, -1.08, 1.);
   state.Add("y", 0., 0.1);
   const auto minimum = MnMigrad(fcn, state)(0, 0.01);
   const auto before = fcn.calls;
   const auto contour = MnContours(fcn, minimum).Contour(0, 1, 12);
   const auto actual = fcn.calls - before;

   double worst = 0.;
   std::cout << std::setprecision(17);
   for (auto [x, y] : contour()) {
      const double error = fcn.value(x, y) - minimum.Fval() - fcn.Up();
      if (std::abs(error) > std::abs(worst))
         worst = error;
      std::cout << x << ' ' << y << ' ' << error << '\n';
   }
   std::cout << "valid fit " << minimum.IsValid() << " min " << minimum.Fval()
             << " MINOS " << contour.XMinosError().IsValid() << ' ' << contour.YMinosError().IsValid()
             << " count " << contour().size() << " worst " << worst
             << " reported " << contour.NFcn() << " actual " << actual << '\n';
}
