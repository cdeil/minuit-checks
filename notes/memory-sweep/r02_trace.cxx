// Minuit2Minimizer with print level 100 (trace object), then again with level 0: the builder keeps the deleted object.
#include "common.h"
int main()
{
   Minuit2Minimizer m;
   auto f = [](const double *x) { return (x[0] - 1) * (x[0] - 1); };
   ROOT::Math::Functor fn(f, 1);
   m.SetFunction(fn);
   m.SetVariable(0, "x", 3, 1);
   m.SetPrintLevel(100);
   m.Minimize();
   m.SetPrintLevel(0);
   m.SetVariableValue(0, 5);
   m.Minimize();
   std::cout << "RESULT ok\n";
}
