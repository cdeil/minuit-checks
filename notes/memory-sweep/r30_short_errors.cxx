// Fewer errors than parameters.
#include "common.h"
int main()
{
   std::vector<double> p(40, 1.), e(2, 1.);
   MnUserParameterState s(p, e);
   std::cout << "RESULT " << s.Error(39) << '\n';
}
