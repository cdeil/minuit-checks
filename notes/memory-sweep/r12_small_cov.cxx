// A start covariance with fewer rows than there are free parameters.
#include "common.h"
int main()
{
   MnUserParameterState s = two();
   s.Add("c", 1., 1.);
   MnUserCovariance cov(2);
   cov(0, 0) = cov(1, 1) = 1;
   s.AddCovariance(cov);
   std::cout << "RESULT " << s.IntCovariance()(2, 2) << '\n';
}
