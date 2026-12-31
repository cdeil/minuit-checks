// Lead 8b. Equal correlations of 1 - 1e-6 between 20 parameters. All exact errors are 1, the minimum value is 0.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMatrix.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <string>
#include <random>
using namespace ROOT::Minuit2;

constexpr unsigned n = 20;
struct Correlated : FCNBase {
   double operator()(std::vector<double> const &x) const override
   {
      const double rho = 1 - 1e-6, k = rho / (1 + (n - 1) * rho);
      double r = 0;
      for (unsigned i = 0; i < n; ++i)
         for (unsigned j = 0; j < n; ++j)
            r += (x[i] - c[i]) * ((i == j) - k) / (1 - rho) * (x[j] - c[j]);
      return r;
   }
   double Up() const override { return 1; }
   std::vector<double> c = std::vector<double>(n);
};

int main()
{
   std::mt19937 gen(1);
   int valid = 0, wrong = 0, accurate = 0, caught = 0, good = 0, alarm = 0;
   for (int k = 0; k < 50; ++k) {
      Correlated f;
      for (double &c : f.c)
         c = 1 + gen() / 4294967296.;
      MnUserParameters p;
      for (unsigned i = 0; i < n; ++i)
         p.Add("p" + std::to_string(i), 0, 0.1);
      FunctionMinimum m = MnMigrad(f, p)();
      if (!m.IsValid())
         continue;
      ++valid;
      // one reported standard deviation along the common direction, which is the weakest one here
      auto const &cov = m.UserState().Covariance();
      double quad = 0;
      for (unsigned i = 0; i < n; ++i)
         for (unsigned j = 0; j < n; ++j)
            quad += cov(i, j) / n;
      std::vector<double> a = m.UserState().Params(), b = a;
      for (unsigned i = 0; i < n; ++i) {
         a[i] += std::sqrt(quad / n);
         b[i] -= std::sqrt(quad / n);
      }
      const double rise = ((f(a) + f(b)) / 2 - m.Fval()) / m.Up();
      const bool bad = m.Fval() > 0.01;
      (bad ? wrong : good)++;
      accurate += bad && m.HasAccurateCovar();
      (bad ? caught : alarm) += rise < 0.5;
      if (k < 4)
         std::printf("valid 1  accurate %d  made posdef %d  F - Fmin %.3g  edm %.2g  error %.2g  rise %.2g\n",
                     m.HasAccurateCovar(), m.HasMadePosDefCovar(), m.Fval(), m.Edm(), m.UserState().Error(0u), rise);
   }
   std::printf("valid %d of 50, F - Fmin > 0.01 in %d, of those accurate %d, rise below 0.5 in %d; %d more at the minimum with errors below 0.01, rise below 0.5 in %d\n", valid,
               wrong, accurate, caught, good, alarm);
}
