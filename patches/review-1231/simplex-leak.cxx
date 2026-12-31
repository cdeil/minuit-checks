#include "Minuit2/FCNBase.h"
#include "Minuit2/MnSimplex.h"
#include "Minuit2/MnUserParameterState.h"
#include "Minuit2/FunctionMinimum.h"
#include <sys/resource.h>
#include <cstdio>
#include <string>
#include <vector>
using namespace ROOT::Minuit2;
struct Bowl : FCNBase {
   double operator()(const std::vector<double> &p) const override
   {
      double s = 0;
      for (size_t i = 0; i < p.size(); ++i)
         s += (i + 1) * (p[i] - 1) * (p[i] - 1);
      return s;
   }
   double Up() const override { return 1.; }
};
static double rssMB()
{
   rusage u;
   getrusage(RUSAGE_SELF, &u);
#ifdef __APPLE__
   return u.ru_maxrss / 1e6;
#else
   return u.ru_maxrss / 1e3;
#endif
}
int main()
{
   Bowl fcn;
   MnUserParameterState state;
   for (int i = 0; i < 200; ++i)
      state.Add("p" + std::to_string(i), 0., 0.1);
   double r0 = rssMB();
   for (int k = 0; k < 3; ++k) {
      FunctionMinimum min = MnSimplex(fcn, state)(200000, 1e-12);
      std::printf("run %d: nfcn %d, max RSS grew by %.1f MB\n", k, min.NFcn(), rssMB() - r0);
   }
}
