// Two fits in a row: when is the covariance of the second called accurate, and is it?
//
// Correlated functions of 1 to 10 parameters with a known covariance at the minimum. Between the two fits nothing
// happens, a value moves, a parameter is fixed and released, or the state is built again from values and covariance.
// One line per strategies and action. Errors are compared with the exact ones, 10% is the limit.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMatrix.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <random>
using namespace ROOT::Minuit2;
struct Fcn : FCNBase {
   unsigned n = 1;
   double rho = 0, quartic = 0;
   std::vector<double> c, w;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      double sum = 0, squares = 0, extra = 0;
      for (unsigned i = 0; i < n; ++i) {
         const double z = (p[i] - c[i]) / w[i];
         sum += z;
         squares += z * z;
         extra += z * z * z * z;
      }
      // inverse of the matrix with 1 on the diagonal and rho elsewhere: every exact error is w[i]
      return (squares - rho / (1 + (n - 1) * rho) * sum * sum) / (1 - rho) + quartic * extra;
   }
};
int main()
{
   MnPrint::SetGlobalLevel(-1);
   const char *actions[] = {"none", "move", "fix-release", "rebuild"};
   std::printf("first\tsecond\taction\tfits\tvalid\taccurate\taccurate_wrong\tright\tcalls\n");
   for (unsigned s1 : {0u, 1u, 3u})
      for (unsigned s2 : {0u, 1u, 2u, 3u})
         for (int action = 0; action < 4; ++action) {
            std::mt19937 rng(17);
            auto uni = [&](double a, double b) { return a + (b - a) * (rng() / 4294967296.); };
            int fits = 0, valid = 0, accurate = 0, wrong = 0, right = 0;
            long calls = 0;
            for (int k = 0; k < 600; ++k) {
               Fcn f;
               f.n = 1 + k % 10;
               f.rho = 1 - std::pow(10., uni(-3, 0));
               f.quartic = k % 2 ? 0.1 : 0.;
               MnUserParameterState st;
               for (unsigned i = 0; i < f.n; ++i) {
                  f.c.push_back(uni(-5, 5));
                  f.w.push_back(std::pow(10., uni(-1, 1)));
                  st.Add("p" + std::to_string(i), f.c[i] + uni(-3, 3) * f.w[i], uni(0.1, 1) * f.w[i]);
               }
               st = MnMigrad(f, st, MnStrategy(s1))().UserState();
               if (!st.HasCovariance())
                  continue;
               const double shift = uni(-1, 1);
               if (action == 1)
                  st.SetValue(0, st.Value(0) + shift * f.w[0]);
               if (action == 2) {
                  st.Fix(0u);
                  st.Release(0u);
               }
               if (action == 3)
                  st = MnUserParameterState(st.Params(), st.Covariance());
               const FunctionMinimum min = MnMigrad(f, st, MnStrategy(s2))();
               bool good = true;
               for (unsigned i = 0; i < f.n; ++i)
                  good = good && std::fabs(min.UserState().Error(i) / f.w[i] - 1) < 0.1;
               ++fits;
               valid += min.IsValid();
               accurate += min.IsValid() && min.HasAccurateCovar();
               wrong += min.IsValid() && min.HasAccurateCovar() && !good;
               right += min.IsValid() && good;
               calls += min.NFcn();
            }
            std::printf("%u\t%u\t%s\t%d\t%d\t%d\t%d\t%d\t%ld\n", s1, s2, actions[action], fits, valid, accurate, wrong, right,
                        calls);
         }
}
