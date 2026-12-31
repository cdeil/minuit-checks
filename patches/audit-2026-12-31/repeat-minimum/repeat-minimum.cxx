#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"

#include <cmath>
#include <iomanip>
#include <iostream>

double Loss(const double *p)
{
   // Loss'(x) = x (x - 1/8) (x - 1) (x - 3/2) (x - 2).
   const double x = p[0];
   return x * x * (3. / 16. + x * (-61. / 48. + x * (113. / 64. + x * (-37. / 40. + x / 6.))));
}

int main()
{
   ROOT::Math::Functor loss(Loss, 1);
   ROOT::Minuit2::Minuit2Minimizer fit(ROOT::Minuit2::kMigrad);
   fit.SetFunction(loss);
   fit.SetPrintLevel(-1);
   fit.SetStrategy(1);
   fit.SetTolerance(0.01);
   fit.SetErrorDef(0.2);
   fit.SetVariable(0, "x", 0., 0.01);
   if (!fit.Minimize())
      return 2;

   double lower, upper;
   const bool ok = fit.GetMinosError(0, lower, upper);
   const bool fixed = fit.IsFixedVariable(0);
   const double evaluated = Loss(fit.X());
   std::cout << std::setprecision(17) << "ok=" << ok << " MinosStatus=" << fit.MinosStatus()
             << " x=" << fit.X()[0] << " MinValue=" << fit.MinValue() << " Loss(x)=" << evaluated
             << " NFree=" << fit.NFree() << " fixed=" << fixed << '\n';

   if (ok || fit.MinosStatus() != 10)
      return 2;
   return fixed || fit.NFree() != 1 || std::abs(evaluated - fit.MinValue()) > 1e-12;
}
