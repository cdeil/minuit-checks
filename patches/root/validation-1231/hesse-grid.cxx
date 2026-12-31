// Alternate signs in a Rosenbrock chain and allow MIGRAD enough calls.
// Compare the default budget with an explicit one for the same fit.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Chain : FCNBase {
   mutable int calls = 0;
   double weight;
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      double s = 0.;
      for (size_t i = 0; i + 1 < p.size(); ++i) {
         const double a = p[i + 1] - p[i] * p[i], b = 1 - p[i];
         s += weight * a * a + b * b;
      }
      return s;
   }
   double Up() const override { return 1.; }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::puts("n weight start strategy budget fit nfcn gap valid accurate hesse_limit actual reported edm above");
   for (int n : {2, 3, 5, 8})
      for (double weight : {100., 1000., 1e4})
         for (double start : {-5., -3., -1.2, 2., 5.})
            for (unsigned strategy : {0u, 1u, 2u})
               for (unsigned budget : {0u, 1000000u, 3u}) {
                  Chain f;
                  f.weight = weight;
                  MnUserParameterState p;
                  for (int i = 0; i < n; ++i)
                     p.Add("p" + std::to_string(i), i % 2 ? -start : start, 0.1);
                  auto m = MnMigrad(f, p, MnStrategy(strategy))(1000000);
                  const int before = f.calls, nfcn = m.NFcn();
                  const bool ok = m.IsValid();
                  MnHesse{MnStrategy(strategy)}(f, m, budget);
                  std::printf("%d %g %g %u %u %d %d %.17g %d %d %d %d %d %.17g %d\n", n, weight, start,
                              strategy, budget, ok, nfcn, m.Fval(), m.IsValid(), m.HasAccurateCovar(),
                              m.Error().HasReachedCallLimit(), f.calls - before, m.NFcn() - nfcn, m.Edm(),m.IsAboveMaxEdm());
               }
}
