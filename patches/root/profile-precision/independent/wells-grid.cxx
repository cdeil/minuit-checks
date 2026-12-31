#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

using namespace ROOT::Minuit2;

struct Wells : FCNBase {
   double offset, cost, rate, barrier, skew, slope, bend;
   bool single;

   template<class T>
   T Eval(T x, T y) const
   {
      const auto XX = x * x;
      const auto Y = y - T(slope) * x / (1 + XX) - T(bend) * XX / (1 + XX);
      const auto S = T(0.5) + Y * (T(0.75) - Y * Y * T(0.25));
      const auto D = Y * Y - 1;
      const auto Q = T(skew) * Y;
      return T(offset) + XX + T(barrier) * D * D * (1 + Q + Q * Q)
             + (T(cost) - T(rate) * XX) * S;
   }

   double operator()(const std::vector<double> &p) const override
   {
      return single ? Eval<float>(p[0], p[1]) : Eval<double>(p[0], p[1]);
   }
   double Up() const override { return 1.; }
};

int main(int argc, char **argv)
{
   const bool single = argc < 2 || std::atoi(argv[1]);
   const int only = argc > 2 ? std::atoi(argv[2]) : -1;
   MnPrint::SetGlobalLevel(argc > 3 ? std::atoi(argv[3]) : -1);
   std::puts("id single strat off cost rate barrier skew slope bend start valid cov gap x0 y0 lo hi true_lo true_hi fit_lo fit_hi valid_lo valid_hi limit_lo limit_hi max_lo max_hi new_lo new_hi calls");
   int id = -1;
   for (int strat : {1, 2})
   for (double offset : {16., 64., 256., 1024., 4096.})
   for (double cost : {.1, .2, .4})
   for (double rate : {.3, .5, .8})
   for (double barrier : {0.005, 0.02, 0.1, 0.5, 2.})
   for (double skew : {0., 0.5, 2.})
   for (double slope : {-.4, 0., .4})
   for (double bend : {-.3, 0., .3})
   for (double start : {0., 0.01, 0.06, -0.07}) {
      ++id;
      if (only >= 0 && id != only)
         continue;
      Wells f;
      f.single = single;
      f.offset = offset;
      f.cost = cost;
      f.rate = rate;
      f.barrier = barrier;
      f.skew = skew;
      f.slope = slope;
      f.bend = bend;
      MnUserParameterState state;
      state.Add("x", start, 0.13);
      state.Add("y", -1. + start * 0.5, 0.13);
      // The shifted y variable always lies inside [-2, 2] and can attain both wells.
      state.SetLimits(1, -1.5, 1.5);
      if (single)
         state.SetPrecision(1.e-7);
      const auto strategy = MnStrategy(strat);
      const auto m = MnMigrad(f, state, strategy)();
      const double x0 = m.UserState().Value(0);
      const double y0 = m.UserState().Value(1);
      const double gap = f.Eval<double>(x0, y0) - offset;
      const auto endpoint = [&](double level) {
         return std::max(std::sqrt(level), std::sqrt((level - cost) / (1 - rate)));
      };
      MinosError e;
      if (m.IsValid())
         e = MnMinos(f, m, strategy).Minos(0);
      std::printf("%d %d %d %.0f %.1f %.1f %.3f %.1f %.1f %.1f %.2f %d %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %d %d %d %d %d %d %d %d %u\n",
                  id, single, strat, offset, cost, rate, barrier, skew, slope, bend, start,
                  m.IsValid(), m.UserState().CovarianceStatus(), gap, x0, y0,
                  m.IsValid() ? x0 + e.Lower() : 0., m.IsValid() ? x0 + e.Upper() : 0., -endpoint(1.), endpoint(1.),
                  -endpoint(1 + gap), endpoint(1 + gap), e.LowerValid(), e.UpperValid(), e.AtLowerLimit(),
                  e.AtUpperLimit(), e.AtLowerMaxFcn(), e.AtUpperMaxFcn(), e.LowerNewMin(), e.UpperNewMin(), e.NFcn());
   }
}
