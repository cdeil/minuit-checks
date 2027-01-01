// Minuit2Minimizer::Scan accepts the index one past the last parameter.
#include "common.h"
int main()
{
   Minuit2Minimizer m;
   auto f = [](const double *x) { return x[0] * x[0]; };
   ROOT::Math::Functor fn(f, 1);
   m.SetFunction(fn);
   m.SetVariable(0, "x", 3, 1);
   unsigned int n = 5;
   double x[5], y[5];
   std::cout << "RESULT " << m.Scan(1, n, x, y, -1, 1) << '\n';
}
