// Lead 1. A failed HESSE sets the error of every free parameter to zero.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
using namespace ROOT::Minuit2;

struct Unused : FCNBase { // y does not enter
   double operator()(std::vector<double> const &x) const override { return (x[0] - 1) * (x[0] - 1); }
   double Up() const override { return 1; }
};
struct Parabola : FCNBase {
   double operator()(std::vector<double> const &x) const override
   {
      return (x[0] - 1) * (x[0] - 1) + (x[1] - 2) * (x[1] - 2);
   }
   double Up() const override { return 1; }
};

void show(const char *name, FunctionMinimum const &m)
{
   auto const &s = m.UserState();
   std::printf("%-34s valid %d  errors %g %g  1/g2 estimate %g %g\n", name, m.IsValid(), s.Error(0), s.Error(1),
               std::sqrt(2 * m.Up() * m.Error().InvHessian()(0, 0)),
               std::sqrt(2 * m.Up() * m.Error().InvHessian()(1, 1)));
}

int main()
{
   MnUserParameters p;
   p.Add("x", 0, 0.1);
   p.Add("y", 0, 0.1);
   Unused f;
   show("unused parameter, MIGRAD", MnMigrad(f, p)());
   Parabola g;
   FunctionMinimum m = MnMigrad(g, p)();
   show("parabola, MIGRAD", m);
   MnHesse()(g, m, 1); // one call is not enough
   show("parabola, HESSE with 1 call", m);
}
