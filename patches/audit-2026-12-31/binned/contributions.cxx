#include <Fit/BinData.h>
#include <Fit/PoissonLikelihoodFCN.h>
#include <Math/WrappedParamFunction.h>

#include <cmath>
#include <iomanip>
#include <iostream>

int main()
{
   const double start[]{1.};
   ROOT::Math::WrappedParamFunction model(+[](const double *, const double *p) { return *p; }, 1, start, start + 1);
   std::cout << std::setprecision(17);
   for (int k = 0; k < 64; ++k) {
      ROOT::Fit::BinData data(3, 1, ROOT::Fit::BinData::kValueError);
      data.Add(0.5, k, 1.);
      data.Add(1.5, 1. + k % 5, 1.);
      data.Add(2.5, 0., 1.);
      const ROOT::Fit::PoissonLLFunction cost(data, model);
      for (int j = 1; j <= 64; ++j) {
         const double p = j;
         double sum = 0., reference = 0.;
         for (unsigned i = 0; i < data.Size(); ++i) {
            sum += cost.DataElement(&p, i, nullptr, nullptr, false);
            const double n = data.Value(i);
            reference += p - n + (n > 0. ? n * std::log(n / p) : 0.);
         }
         const double scalar = cost(&p);
         std::cout << k << ' ' << j << ' ' << reference << ' ' << scalar << ' ' << sum << ' '
                   << data.SumOfContent() << '\n';
      }
   }
}
