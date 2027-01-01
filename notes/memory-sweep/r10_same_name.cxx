// Two variables with the same name: SetVariable returns false and warns, Minimize then reads past the parameters.
#include "common.h"
int main()
{
   Minuit2Minimizer m;
   auto f = [](const double *x) { return (x[0] - 1) * (x[0] - 1); };
   ROOT::Math::Functor fn(f, 2);
   m.SetFunction(fn);
   m.SetVariable(0, "x", 3, 1);
   m.SetVariable(1, "x", 3, 1);
   std::cout << "RESULT " << m.Minimize() << '\n';
}
