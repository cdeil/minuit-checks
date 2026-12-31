// Calls of Minuit2Minimizer::Minimize() with SetValidError(true) for limits around the need of MIGRAD.
// Build with hesse-own-budget. Compares three limits for the HESSE that follows MIGRAD:
//   master     what MIGRAD left
//   own        a fresh limit of the same size (the branch)
//   reserve    what MIGRAD left, but at least one regular pass over the diagonal: 1 + 2 n cycles
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <algorithm>
#include <cstdio>
#include <random>
using namespace ROOT::Minuit2;
struct Chain : FCNBase {
   double link = 10;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      double s = 0;
      for (size_t i = 0; i < p.size(); ++i) {
         s += (p[i] - 1) * (p[i] - 1);
         if (i + 1 < p.size())
            s += link * (p[i + 1] - p[i] * p[i]) * (p[i + 1] - p[i] * p[i]);
      }
      return s;
   }
};
int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::mt19937 rng(3);
   auto uni = [&](double a, double b) { return a + (b - a) * (rng() / 4294967296.); };
   std::printf("n\tstrategy\tfits\tvalid_master\tvalid_own\tvalid_reserve\tover_own\tover_reserve\tmax_ratio_own\tmax_ratio_reserve\tmax_hesse_calls\n");
   for (unsigned n : {1u, 2u, 4u, 10u, 30u}) {
      for (unsigned strategy : {0u, 1u}) {
         int fits = 0, ok[3] = {}, over[3] = {}, most = 0;
         double ratio[3] = {};
         for (int k = 0; k < 100; ++k) {
            Chain fcn;
            fcn.link = uni(1, 20);
            MnUserParameterState st;
            for (unsigned i = 0; i < n; ++i)
               st.Add("p" + std::to_string(i), uni(-1, 2), 0.1);
            const int need = MnMigrad(fcn, st, MnStrategy(strategy))(100000).NFcn();
            for (int limit : {need + 1, need + 1 + need / 10, need + 1 + need / 2}) {
               for (int mode = 0; mode < 3; ++mode) {
                  FunctionMinimum min = MnMigrad(fcn, st, MnStrategy(strategy))(limit);
                  if (!min.IsValid())
                     break;
                  fits += mode == 0;
                  const int before = min.NFcn(), left = std::max(1, limit - before);
                  if (min.Error().Dcovar() != 0) {
                     const int reserve = 1 + 2 * n * MnStrategy(strategy).HessianNCycles();
                     MnHesse{MnStrategy(strategy)}(fcn, min, mode == 0 ? left : mode == 1 ? limit : std::max(left, reserve));
                     most = std::max(most, min.NFcn() - before);
                  }
                  ok[mode] += min.IsValid();
                  over[mode] += min.NFcn() > limit;
                  ratio[mode] = std::max(ratio[mode], min.NFcn() / double(limit));
               }
            }
         }
         std::printf("%u\t%u\t%d\t%d\t%d\t%d\t%d\t%d\t%.2f\t%.2f\t%d\n", n, strategy, fits, ok[0], ok[1], ok[2], over[1],
                     over[2], ratio[1], ratio[2], most);
      }
   }
}
