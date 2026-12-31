// Alternate between coarse precision and default precision with a large offset.
// A valley has an analytic profile on both axes. Preserve the draw order of the original 6000-fit probe.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;
struct Valley : FCNBase {
   double offset, a, c;
   mutable int calls = 0;
   double gap(const std::vector<double> &p) const
   {
      const double t = p[1] - p[0] * p[0];
      return a * p[0] * p[0] + c * t * t;
   }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const double t = p[1] - p[0] * p[0];
      return offset + a * p[0] * p[0] + c * t * t;
   }
   double Up() const override { return 1.; }
};

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   const int count = argc > 1 ? std::atoi(argv[1]) : 6000;
   std::mt19937 rng(argc > 2 ? std::atoi(argv[2]) : 424242);
   std::uniform_real_distribution<double> u(0, 1);
   std::puts("id coarse valid minos offset a c x y step strategy gap lo hi miss conditional nfcn calls");
   for (int i = 0; i < count; ++i) {
      Valley f;
      const int coarse = i % 2;
      f.offset = std::pow(10., coarse ? 1 + 5 * u(rng) : 5 + 4 * u(rng));
      f.a = std::pow(10., 0.7 * u(rng));
      f.c = f.a * f.a * std::pow(10., 0.3 + 1.7 * u(rng));
      const double x = -3 + 6 * u(rng), y = -3 + 6 * u(rng), err = std::pow(10., -1 + u(rng));
      const unsigned strat = 1 + (rng() % 2);
      MnUserParameterState st;
      st.Add("x", x, err);
      st.Add("y", y, err);
      if (coarse)
         st.SetPrecision(1e-7);
      auto m = MnMigrad(f, st, MnStrategy(strat))();
      const double gap = f.gap(m.UserState().Params());
      int valid = 0;
      double lo = 0., hi = 0.;
      if (m.IsValid()) {
         auto e = MnMinos(f, m, MnStrategy(strat)).Minos(1);
         valid = e.IsValid();
         lo = m.UserState().Value(1) + e.Lower();
         hi = m.UserState().Value(1) + e.Upper();
      }
      const auto miss = [&](double level) {
         const double lower = -std::sqrt(level / f.c), upper = level / f.a + f.a / (4 * f.c);
         return std::max(std::abs(lo / lower - 1.), std::abs(hi / upper - 1.));
      };
      std::printf("%d %d %d %d %.17g %.17g %.17g %.17g %.17g %.17g %u %.17g %.17g %.17g %.17g %.17g %d %d\n",
                  i, coarse, m.IsValid(), valid, f.offset, f.a, f.c, x, y, err, strat, gap, lo, hi, miss(1.), miss(1. + gap),
                  m.NFcn(), f.calls);
   }
}
