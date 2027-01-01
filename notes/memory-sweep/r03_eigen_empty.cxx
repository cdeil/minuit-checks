// Eigenvalues of the covariance of a fit that has none.
#include "common.h"
int main()
{
   MnUserParameterState s = two(); // no covariance, as after SIMPLEX or a failed fit
   std::cout << "RESULT " << MnEigen()(s.Covariance()).size() << '\n';
}
