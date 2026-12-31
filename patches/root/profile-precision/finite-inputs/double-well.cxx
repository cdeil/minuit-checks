#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <cmath>
#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

class DoubleWell final : public FCNBase {
public:
   bool roundToFloat = true;
   mutable unsigned calls = 0;
   mutable unsigned nonfinite = 0;

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      nonfinite += !std::isfinite(p[0]) || !std::isfinite(p[1]);
      const double xSquare = p[0] * p[0];
      const double ySquare = p[1] * p[1];
      const double objective = 16. + xSquare + ySquare * (1. - 5. * ySquare + 3. * ySquare * ySquare);
      return roundToFloat ? static_cast<float>(objective) : objective;
   }

   double Up() const override { return 1.; }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   for (const bool roundToFloat : {true, false}) {
      DoubleWell fcn;
      fcn.roundToFloat = roundToFloat;
      MnUserParameterState state;
      state.Add("x", .00323, .03125);
      state.Add("y", 0., .5);
      const auto minimum = MnMigrad(fcn, state, MnStrategy(0))(120, .1);
      const auto &fit = minimum.UserState();
      std::cout << "rounded=" << roundToFloat << " valid-min=" << minimum.IsValid()
                << " x-error=" << fit.Error(0) << " y-error=" << fit.Error(1)
                << " initial-fval=" << minimum.Fval() << " fit-calls=" << fcn.calls
                << " fit-nonfinite=" << fcn.nonfinite << '\n';
      fcn.calls = 0;
      fcn.nonfinite = 0;
      const auto result = MnMinos(fcn, minimum, 0).Minos(1, 120, .1);
      std::cout << "lower-new-min=" << result.LowerNewMin() << " upper-new-min=" << result.UpperNewMin()
                << " upper-y=" << result.UpperState().Value(1) << " upper-fval=" << result.UpperState().Fval()
                << " profile-calls=" << result.NFcn() << "/" << fcn.calls << " profile-nonfinite=" << fcn.nonfinite
                << '\n';
   }
}
