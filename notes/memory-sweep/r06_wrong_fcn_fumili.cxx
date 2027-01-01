// Minuit2Minimizer("fumili") with an FCN set by SetFCN that is not a FumiliFCNBase.
// It says "Wrong FCN type; try to use default minimizer", does not do that, and crashes.
#include "common.h"
int main()
{
   Minuit2Minimizer m("fumili");
   m.SetFCN(2, std::make_unique<Quad>());
   m.SetVariable(0, "x", 3, 1);
   m.SetVariable(1, "y", 3, 1);
   std::cout << "RESULT " << m.Minimize() << '\n';
}
