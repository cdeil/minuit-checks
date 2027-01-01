// MINOS in the ROOT interface with 600 parameters: the default call limit does not fit into int.
#include "common.h"
int main()
{
   const int n = 600;
   Minuit2Minimizer m;
   m.SetStrategy(0);
   m.SetErrorDef(1);
   auto f = [](const double *x) { double s = 0; for (int i = 0; i < n; ++i) s += x[i] * x[i]; return s; };
   ROOT::Math::Functor fn(f, n);
   m.SetFunction(fn);
   for (int i = 0; i < n; ++i) m.SetVariable(i, "p" + std::to_string(i), 0.1, 1);
   double lo = 0, up = 0;
   std::cout << "RESULT " << m.Minimize() << m.GetMinosError(0, lo, up) << " " << lo << " " << up << '\n';
}
