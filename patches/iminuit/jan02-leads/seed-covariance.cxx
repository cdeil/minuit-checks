// Lead 2. A second MIGRAD takes the covariance of the first as exact, and calls it accurate.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnUserParameterState.h"
#include <cstdio>
using namespace ROOT::Minuit2;

struct Rosenbrock : FCNBase {
   double operator()(std::vector<double> const &x) const override
   {
      const double a = 1 - x[0], b = x[1] - x[0] * x[0];
      return a * a + 100 * b * b;
   }
   double Up() const override { return 1; }
};
struct Weak : FCNBase { // the sum is known to 0.01, both parameters to 707
   double operator()(std::vector<double> const &x) const override
   {
      const double a = x[0] - 3, b = x[1] - 3;
      return 1e4 * (a + b) * (a + b) + 1e-6 * (a * a + b * b);
   }
   double Up() const override { return 1; }
};

void run(const char *name, FCNBase const &f, unsigned strategy, double exact)
{
   MnUserParameters p;
   p.Add("x", 0, 0.1);
   p.Add("y", 0, 0.1);
   MnUserParameterState s(p);
   for (int i = 1; i <= 3; ++i) {
      FunctionMinimum m = MnMigrad(f, s, MnStrategy(strategy))();
      s = m.UserState();
      std::printf("%-10s strategy %u  MIGRAD %d  valid %d  accurate %d  status %d  dcovar %-8.2g  error %-8.4g exact %g\n",
                  name, strategy, i, m.IsValid(), m.HasAccurateCovar(), s.CovarianceStatus(), m.Error().Dcovar(),
                  s.Error(0), exact);
   }
}

int main()
{
   run("rosenbrock", Rosenbrock(), 0, 1);
   run("weak", Weak(), 1, 707.1);
}
