// MINOS for a sum of bounded parabolas (robust loss). One value is exactly minimum + up, the parabola then has all three
// points on one side and the index 3 is used for an array of three. Without argument: search the first such case by seed.
#include "common.h"
#include <cstdlib>
#include <random>
struct F : FCNBase {
   std::vector<double> d, w;
   double operator()(std::vector<double> const &v) const override
   { double s = 0; for (std::size_t i = 0; i < d.size(); ++i) { double r = (v[0] - d[i]) * w[i]; s += std::min(r * r, 1.); } return s; }
   double Up() const override { return 1.; }
};
int main(int argc, char **argv)
{
   const long only = argc > 1 ? std::atol(argv[1]) : -1;
   std::mt19937 g(1); std::uniform_real_distribution<double> u(0, 1);
   for (long i = 0; i < 20000; ++i) {
      F f; int m = 1 + int(3 * u(g));
      for (int j = 0; j < m; ++j) { f.d.push_back(u(g)); f.w.push_back(0.2 + 2 * u(g)); }
      MnUserParameterState s; s.Add("x", u(g), 0.3);
      if (only >= 0 && i != only) continue;
      FunctionMinimum min = MnMigrad(f, s)();
      if (!min.IsValid()) continue;
      std::cerr << "case " << i << '\n';
      MinosError e = MnMinos(f, min).Minos(0);
      if (only >= 0) {
         std::cout.precision(17);
         for (int j = 0; j < m; ++j) std::cout << "d " << f.d[j] << " w " << f.w[j] << '\n';
         std::cout << "RESULT x " << min.UserState().Value(0u) << " error " << min.UserState().Error(0u) << " minos " << e.Lower() << " " << e.Upper() << " valid " << e.LowerValid() << e.UpperValid()
                   << " f-fmin there " << f({min.UserState().Value(0u) + e.Lower()}) - min.Fval() << " " << f({min.UserState().Value(0u) + e.Upper()}) - min.Fval() << '\n';
      }
   }
}
