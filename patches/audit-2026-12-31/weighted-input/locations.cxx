// Gaussian mean with known unit width. Count actual density evaluations too.
#include "Fit/Fitter.h"
#include "Fit/UnBinData.h"
#include "Math/WrappedParamFunction.h"

#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>

namespace {
int calls;

double density(const double *x, const double *mean)
{
   ++calls;
   const double z = *x - *mean;
   return 0.3989422804014327 * std::exp(-0.5 * z * z);
}
} // namespace

int main()
{
   using ROOT::Fit::UnBinData;
   std::cout << std::setprecision(17);
   for (unsigned trial = 0; trial < 240; ++trial) {
      const unsigned n = 4 + trial % 17;
      std::array<double, 20> x{}, w{};
      double sum = 0., squares = 0., weighted = 0.;
      for (unsigned i = 0; i < n; ++i) {
         x[i] = (static_cast<int>(trial % 9) - 4) * .5 + std::sin(i + trial * .17);
         w[i] = (1 + (13 * i + trial) % 18) * .25;
         sum += w[i];
         squares += w[i] * w[i];
         weighted += w[i] * x[i];
      }
      const ROOT::Fit::DataRange range(-5., 5.);
      const double *columns[] = {x.data(), w.data()};
      UnBinData arrays(n, x.data(), w.data(), true);
      UnBinData owned(n, 1, true);
      UnBinData ranged(range, n, 1, true);
      UnBinData options(ROOT::Fit::DataOptions{}, range, n, 1, true);
      UnBinData wrapped(n, 1, columns, true);
      for (auto *data : {&owned, &ranged, &options})
         for (unsigned i = 0; i < n; ++i)
            data->Add(x[i], w[i]);
      unsigned method = 0;
      for (auto *data : {&arrays, &owned, &ranged, &options, &wrapped}) {
         if (!data->IsWeighted() || data->NDim() != 1 || data->Size() != n)
            return 2;
         for (unsigned i = 0; i < n; ++i)
            if (data->Coords(i)[0] != x[i] || data->Weight(i) != w[i])
               return 3;
         double start = trial % 2 ? -1. : 1.;
         ROOT::Math::WrappedParamFunction model(&density, 1, 1, &start);
         ROOT::Fit::Fitter fitter;
         fitter.SetFunction(model);
         auto &cfg = fitter.Config();
         cfg.SetMinimizer("Minuit2", "Migrad");
         cfg.MinimizerOptions().SetPrintLevel(-1);
         cfg.MinimizerOptions().SetTolerance(1.e-4);
         cfg.SetWeightCorrection(true);
         calls = 0;
         const bool ok = fitter.Fit(*data);
         const auto &fit = fitter.Result();
         std::cout << trial << ' ' << method++ << ' ' << ok << ' ' << fit.IsValid() << ' ' << fit.Status() << ' '
                   << fit.NCalls() << ' ' << calls << ' ' << fit.Parameter(0) << ' ' << weighted / sum << ' '
                   << fit.Error(0) << ' ' << std::sqrt(squares) / sum << '\n';
      }
   }
}
