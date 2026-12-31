#include <Minuit2/FumiliFCNBase.h>
#include <Minuit2/FumiliMinimizer.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnUserParameters.h>

#include <iostream>

using namespace ROOT::Minuit2;

class Parabola : public FumiliFCNBase {
public:
   Parabola() : FumiliFCNBase(1) {}

   double operator()(const std::vector<double> &x) const override { return (x[0] - 1.) * (x[0] - 1.); }
   double Up() const override { return 1.; }

   void EvaluateAll(const std::vector<double> &x) override
   {
      SetFCNValue((*this)(x));
      Gradient()[0] = 2 * (x[0] - 1.);
      Hessian()[0] = 2.;
   }
};

int main()
{
   MnPrint::SetGlobalLevel(3);
   Parabola fcn;
   MnUserParameters parameters;
   parameters.Add("x", -2., 0.3);
   const auto result = FumiliMinimizer{}.Minimize(fcn, MnUserParameterState{parameters}, MnStrategy(0));
   std::cout << result.IsValid() << ' ' << result.Fval() << ' ' << result.UserState().Value(0) << '\n';
}
