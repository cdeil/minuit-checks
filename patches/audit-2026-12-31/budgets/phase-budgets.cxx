#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/MnCross.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPrint.h>

#include <cstdio>
#include <vector>

using namespace ROOT::Minuit2;

struct Objective : FCNBase {
   mutable unsigned int calls = 0;
   double quartic = 0.;

   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      double sum = 0.;
      for (double v : x)
         sum += v * v + quartic * v * v * v * v;
      return sum;
   }

   double Up() const override { return 1.; }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   Objective f;
   auto state = MnUserParameterState(std::vector<double>(6), std::vector<double>(6, 0.1));
   for (unsigned int strategy : {0, 1, 2, 3}) {
      f.calls = 0;
      auto min = MnMigrad(f, state, MnStrategy{strategy})(1);
      std::printf("seed strategy %u, budget 1, actual %u, reported %d, call limit %d\n",
                  strategy, f.calls, min.NFcn(), min.HasReachedCallLimit());
   }

   f.quartic = 1.;
   state = MnUserParameterState(std::vector<double>{0.}, std::vector<double>{0.1});
   auto min = MnMigrad(f, state)();
   for (unsigned int budget : {1, 2, 3, 10}) {
      f.calls = 0;
      auto up = MnMinos(f, min).Upval(0, budget, 0.001);
      const MinosError error(0, min.UserState().Value(0), MnCross{}, up);
      std::printf("MINOS side budget %u, actual %u, reported %u, valid %d, call limit %d, upper %.10f\n",
                  budget, f.calls, up.NFcn(), up.IsValid(), up.AtMaxFcn(), error.Upper());
   }
}
