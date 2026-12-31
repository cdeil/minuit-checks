#include <Math/Functor.h>
#include <Minuit2/ContoursError.h>
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/Minuit2Minimizer.h>
#include <Minuit2/MnContours.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameters.h>

#include <cmath>
#include <iostream>

using namespace ROOT::Minuit2;

class Quadratic : public FCNBase {
public:
   double operator()(const std::vector<double> &x) const override
   {
      ++fCalls;
      return x[0] * x[0] + x[1] * x[1];
   }
   double Up() const override { return 1.; }
   mutable unsigned int fCalls = 0;
};

int main()
{
   {
      unsigned int evaluations = 0;
      ROOT::Math::Functor function(
         [&](const double *x) {
            ++evaluations;
            return (x[0] - 0.2) * (x[0] - 0.2);
         },
         1);
      Minuit2Minimizer minimizer;
      minimizer.SetFunction(function);
      minimizer.SetLowerLimitedVariable(0, "x", 0.4, 0.1, 0.);
      const bool valid = minimizer.Minimize();
      std::cout << "MINIMIZE valid=" << valid << " status=" << minimizer.Status()
                << " recorded=" << minimizer.NCalls() << " evaluations=" << evaluations << '\n';
      for (int i = 0; i < 2; ++i) {
         const unsigned int before = evaluations;
         double low, high;
         const bool minos = minimizer.GetMinosError(0, low, high);
         std::cout << "MINOS valid=" << minos << " status=" << minimizer.Status()
                   << " minosStatus=" << minimizer.MinosStatus() << " recorded=" << minimizer.NCalls()
                   << " evaluations=" << evaluations - before << " low=" << low << " high=" << high << '\n';
      }
   }
   {
      Quadratic function;
      MnUserParameters parameters;
      parameters.Add("x", 0.3, 0.1);
      parameters.Add("y", 0.3, 0.1);
      const FunctionMinimum minimum = MnMigrad(function, parameters)();
      const unsigned int before = function.fCalls;
      const auto contour = MnContours(function, minimum).Contour(0, 1, 10);
      std::cout << "CONTOUR points=" << contour().size() << " recorded=" << contour.NFcn()
                << " evaluations=" << function.fCalls - before << '\n';
   }
}
