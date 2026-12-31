#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

struct CurvedValley final : FCNBase {
   double operator()(const std::vector<double> &p) const override
   {
      const auto x = p[0];
      const auto y = p[1];
      const auto residual = y - x * x;
      return x * x + y * y + 4 * residual * residual;
   }
   double Up() const override { return 1.; }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   CurvedValley fcn;
   MnUserParameterState state;
   state.Add("x", -2., .125);
   state.Add("y", -2., .125);
   const MnStrategy strategy(0);
   const auto minimum = MnMigrad(fcn, state, strategy)();
   if (!minimum.IsValid())
      return 1;

   const auto err = MnMinos(fcn, minimum, strategy).Minos(1);
   const auto yAxis = (std::sqrt(5.25) - 1) / 2;
   const auto xAxis = std::sqrt(yAxis - .125);
   std::cout << std::setprecision(12);
   std::cout << "Analytical upper axis: x=±" << xAxis << " y=" << yAxis << " F=1\n";
   std::cout << "MINOS upper sample: x=" << err.UpperState().Value(0) << " y=" << err.UpperState().Value(1)
             << " F=" << err.UpperState().Fval() << "\n";

   const auto points = MnContours(fcn, minimum, strategy)(0, 1, 8);
   std::cout << points.size() << " contour points\n";
   if (points.size() != 8)
      return 1;
   const auto top = *std::max_element(points.begin(), points.end(), [](auto l, auto r) { return l.second < r.second; });
   std::cout << "Contour upper point: x=" << top.first << " y=" << top.second << " F=" << fcn({top.first, top.second}) << "\n";
}
