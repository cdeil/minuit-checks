// MnUserParameters::Release on a constant parameter makes it variable in one list and not in the other.
#include "common.h"
int main()
{
   Quad fcn;
   MnUserParameters p;
   p.Add("c", 1.); // constant
   p.Add("a", 3., 1.);
   p.Release("c");
   std::cout << "RESULT " << MnMigrad(fcn, p)().IsValid() << '\n';
}
