#include <Fit/ParameterSettings.h>
#include <Minuit2/NumericalDerivator.h>

#include <iomanip>
#include <iostream>
#include <vector>

using namespace ROOT::Minuit2;

class Quadratic : public FCNBase {
public:
   explicit Quadratic(double offset) : fOffset(offset) {}

   double operator()(const std::vector<double> &x) const override
   {
      ++fCalls;
      const double dx = x[0] - 3;
      return dx * dx + fOffset;
   }

   double Up() const override { return 1; }
   int Calls() const { return fCalls; }

private:
   const double fOffset;
   mutable int fCalls = 0;
};

int main()
{
   std::cout << std::setprecision(16);
   const std::vector<ROOT::Fit::ParameterSettings> unbounded{{"x", 0., 0.5}};
   const std::vector<ROOT::Fit::ParameterSettings> limited{{"x", 0., 0.5, 0., 20.}};
   const double zero = 0;
   const double two = 2;
   const DerivatorElement previous{0., 2., 0.5};
   Quadratic fn(8);
   NumericalDerivator d;
   const auto atZero = d.PartialDerivative(1, &fn, &zero, unbounded, 0, previous);
   std::cout << "center0 value=" << d.GetValue() << " g2=" << atZero.second_derivative
             << " calls=" << fn.Calls() << '\n';
   d.SetupDifferentiate(1, &fn, &two, unbounded);
   std::cout << "center2 value=" << d.GetValue() << " calls=" << fn.Calls() << '\n';
   d.SetupDifferentiate(1, &fn, &two, unbounded);
   std::cout << "same point value=" << d.GetValue() << " calls=" << fn.Calls() << '\n';
   Quadratic other(200);
   d.SetupDifferentiate(1, &other, &two, unbounded);
   std::cout << "new function value=" << d.GetValue() << " calls=" << other.Calls() << '\n';
   d.SetupDifferentiate(1, &other, &two, limited);
   std::cout << "new limits value=" << d.GetValue() << " calls=" << other.Calls() << '\n';
   NumericalDerivator preseeded;
   preseeded.PreseedFVal(17, {&zero, 1});
   int before = fn.Calls();
   preseeded.SetupDifferentiate(1, &fn, &zero, unbounded);
   std::cout << "preseeded value=" << preseeded.GetValue() << " calls=" << fn.Calls() - before << '\n';
}
