// Not a memory error: a covariance for all three parameters with the first one fixed. The last row is removed, not the fixed one.
#include "common.h"
int main()
{
   MnUserParameterState s;
   s.Add("x", 1., 1.); s.Add("y", 1., 1.); s.Add("z", 1., 1.);
   s.Fix(0u);
   MnUserCovariance c(3); c(0, 0) = 1; c(1, 1) = 100; c(2, 2) = 10000;
   s.AddCovariance(c);
   std::cout << "RESULT internal covariance of y and z " << 2 * s.IntCovariance()(0, 0) << " " << 2 * s.IntCovariance()(1, 1) << " (expected 100 10000)\n";
}
