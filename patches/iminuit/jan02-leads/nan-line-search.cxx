// Lead 7. MIGRAD continues with NaN as parameter values after the function returned NaN.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <string>
#include <limits>
using namespace ROOT::Minuit2;

struct Poisson : FCNBase { // sum of x - n log(x), undefined for x < 0
   Poisson(double b) : bad(b) {}
   double operator()(std::vector<double> const &x) const override
   {
      double r = 0, nan = 0;
      for (std::size_t i = 0; i < x.size(); ++i) {
         nan += std::isnan(x[i]);
         r += x[i] - (3. + i) * std::log(x[i]);
      }
      ++calls;
      nanInput += nan > 0;
      return std::isnan(r) ? bad : r;
   }
   double Up() const override { return 0.5; }
   double bad;
   mutable int calls = 0, nanInput = 0;
};

int main()
{
   struct {
      const char *name;
      double value;
   } const bad[] = {{"NaN", std::nan("")}, {"+inf", std::numeric_limits<double>::infinity()}, {"1e100", 1e100}};
   for (auto const &b : bad)
      for (unsigned n : {1, 3, 20}) {
         Poisson f(b.value);
         MnUserParameters p;
         for (unsigned i = 0; i < n; ++i)
            p.Add("p" + std::to_string(i), 100, 1);
         FunctionMinimum m = MnMigrad(f, p)();
         std::printf("undefined = %-5s  n %2u  valid %d  p0 %-8.4g (exact 3)  calls %4d, with NaN parameters %d\n", b.name,
                     n, m.IsValid(), m.UserState().Value(0u), f.calls, f.nanInput);
      }
}
