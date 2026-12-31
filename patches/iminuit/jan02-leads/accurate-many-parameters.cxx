// Lead 8a. With many parameters MIGRAD skips HESSE and calls its approximation accurate.
// A smooth Poisson rate: counts y[i] = 12, log-rates tied to their neighbours with a width of 0.05.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnUserParameterState.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
using namespace ROOT::Minuit2;

struct Chain : FCNBase {
   double operator()(std::vector<double> const &x) const override
   {
      double r = 0;
      for (std::size_t i = 0; i < x.size(); ++i) {
         r += std::exp(x[i]) - (10. + (i * 7) % 5) * x[i];
         if (i)
            r += 200 * (x[i] - x[i - 1]) * (x[i] - x[i - 1]);
      }
      return r;
   }
   double Up() const override { return 0.5; }
};

int main()
{
   for (unsigned n : {5, 20, 40, 60, 100}) {
      Chain f;
      MnUserParameters p;
      for (unsigned i = 0; i < n; ++i)
         p.Add("p" + std::to_string(i), 0, 0.1);
      FunctionMinimum m = MnMigrad(f, p)();
      auto e = m.UserState().Errors();
      const int calls = m.NFcn(), iterations = m.States().size() - 1;
      const double dcovar = m.Error().Dcovar();
      const bool accurate = m.HasAccurateCovar();
      MnHesse()(f, m, 1000000);
      double lo = 1e9, hi = 0;
      for (unsigned i = 0; i < n; ++i) {
         const double r = e[i] / m.UserState().Error(i);
         lo = std::min(lo, r);
         hi = std::max(hi, r);
      }
      std::printf("n %3u  states after the seed %2d  dcovar %-7.2g accurate %d  calls %5d  error / HESSE error %.2f to %.2f\n", n,
                  iterations, dcovar, accurate, calls, lo, hi);
   }
}
