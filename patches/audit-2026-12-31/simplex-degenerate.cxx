#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnSimplex.h>
#include <Minuit2/MnUserParameters.h>

#include <cmath>
#include <iostream>
#include <limits>

using namespace ROOT::Minuit2;

class Objective : public FCNBase {
public:
   enum class Kind { Constant, AlwaysNaN, NaNAtStart };
   explicit Objective(Kind kind) : fKind(kind) {}
   double operator()(const std::vector<double> &x) const override
   {
      if (fKind == Kind::Constant)
         return 3;
      if (fKind == Kind::NaNAtStart && x[0] != 0)
         return (x[0] - 1) * (x[0] - 1);
      return std::numeric_limits<double>::quiet_NaN();
   }
   double Up() const override { return 1.; }

private:
   Kind fKind;
};

int main()
{
   MnUserParameters parameters;
   parameters.Add("x", 0., 0.1);
   for (const auto kind : {Objective::Kind::Constant, Objective::Kind::AlwaysNaN, Objective::Kind::NaNAtStart}) {
      Objective fcn(kind);
      const FunctionMinimum result = MnSimplex(fcn, parameters)();
      std::cout << static_cast<int>(kind) << " valid=" << result.IsValid() << " fval=" << result.Fval()
                << " edm=" << result.Edm() << " error=" << result.UserState().Error(0)
                << " x=" << result.UserState().Value(0) << '\n';
   }
}
