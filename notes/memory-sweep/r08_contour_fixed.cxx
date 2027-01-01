// Minuit2Minimizer::Contour for a fixed parameter. GetMinosError checks this, Contour does not.
#include "common.h"
int main()
{
   Minuit2Minimizer m;
   auto f = [](const double *x) { return x[0] * x[0] + x[1] * x[1] + x[2] * x[2]; };
   ROOT::Math::Functor fn(f, 3);
   m.SetFunction(fn);
   m.SetVariable(0, "x", 3, 1);
   m.SetVariable(1, "y", 3, 1);
   m.SetFixedVariable(2, "z", 0);
   m.Minimize();
   unsigned int n = 10;
   std::vector<double> x(n), y(n);
   std::cout << "RESULT " << m.Contour(0, 2, n, x.data(), y.data()) << '\n';
}
