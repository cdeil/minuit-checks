// SetHessianFunction casts the FCN to FCNAdapter without a check. With an FCN set by SetFCN this writes past the object.
#include "common.h"
int main()
{
   Minuit2Minimizer m;
   m.SetFCN(2, std::make_unique<Quad>());
   m.SetHessianFunction([](std::span<const double>, double *) { return false; });
   std::cout << "RESULT set\n";
}
