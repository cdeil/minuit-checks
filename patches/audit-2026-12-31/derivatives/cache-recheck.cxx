#include <Minuit2/NumericalDerivator.h>

#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

class Quadratic final : public FCNBase {
public:
   double operator()(const std::vector<double> &x) const override
   {
      ++fCalls;
      const double d = x[0] - 3.;
      return fOffset + d * d;
   }
   double Up() const override { return 1.; }
   mutable unsigned fCalls = 0;
   double fOffset = 8.;
};

int main()
{
   const std::vector<ROOT::Fit::ParameterSettings> parameters{{"x", 2., 0.5}};
   const DerivatorElement previous{0., 2., 0.5};
   Quadratic fcn;
   NumericalDerivator d;
   std::cout << std::setprecision(15);
   auto run = [&](const char *name, double x) {
      const auto before = fcn.fCalls;
      const auto result = d.PartialDerivative(1, &fcn, &x, parameters, 0, previous);
      std::cout << name << " center=" << d.GetValue() << " gradient=" << result.derivative
                << " G2=" << result.second_derivative << " actual FCN=" << fcn.fCalls - before << '\n';
   };

   run("initial zero", 0.);
   run("immutable at 2", 2.);
   run("repeat at 2", 2.);
   fcn.fOffset = 208.;
   run("same address and point, new offset", 2.);
#ifdef HAS_CLEAR_VALUE_CACHE
   d.ClearValueCache();
   run("same point after invalidation", 2.);
#endif
   d.PreseedFVal(209., std::vector<double>{2.});
   run("preseed after offset change", 2.);
}
