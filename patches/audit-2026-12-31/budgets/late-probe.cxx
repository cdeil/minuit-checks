#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <cstdio>
#include <vector>

using namespace ROOT::Minuit2;

struct Objective : FCNBase {
   mutable unsigned int calls = 0, mixed = 0;
   bool sparse = false;

   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      unsigned int nonzero = 0;
      double value = 0.;
      for (unsigned int i = 0; i < x.size(); ++i) {
         nonzero += x[i] != 0.;
         value += x[i] * x[i] + (i && !sparse ? 0.125 * x[i] * x[i - 1] : 0.);
      }
      mixed += nonzero > 1;
      return value;
   }

   bool SecondDerivativeAlwaysVanishes(unsigned int, unsigned int) const override { return sparse; }

   double Up() const override { return 1.; }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   for (unsigned int n : {1u, 2u, 4u, 10u}) {
      for (unsigned int s : {0u, 1u, 2u, 3u}) {
         for (int sparse : {0, 1}) {
            if (n != 1 && sparse)
               continue;
            Objective f;
            f.sparse = sparse;
            MnUserParameterState state(std::vector<double>(n), std::vector<double>(n, 0.1));
            const auto min = MnMigrad(f, state, MnStrategy{0})();
            for (unsigned int budget = 1; budget <= 120; budget++) {
               FunctionMinimum copy(min.Seed(), min.States(), min.Up());
               f.calls = f.mixed = 0;
               MnHesse{s}(f, copy, min.NFcn() + budget);
               std::printf("%2u %u %u %3u %3u %3u %d %d %d %d\n", n, s, sparse, budget,
                           f.calls, f.mixed, copy.Error().HasReachedCallLimit(), copy.IsValid(),
                           copy.HasAccurateCovar(), copy.NFcn() - min.NFcn());
            }
         }
      }
   }
}
