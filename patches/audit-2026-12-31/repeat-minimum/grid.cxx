#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>

double BaseLoss(double x)
{
   return x * x * (3. / 16. + x * (-61. / 48. + x * (113. / 64. + x * (-37. / 40. + x / 6.))));
}

int main(int argc, char **)
{
   int id = 0;
   std::cout << std::setprecision(17);
   for (unsigned setting : {0, 1, 2}) {
      for (unsigned strategy : {0, 1, 2}) {
         for (int direction : {-1, 1}) {
            for (int option : {0, direction < 0 ? 1 : 2}) {
               for (double start : {-0.001, 0., 0.001}) {
                  for (double step : {0.005, 0.01, 0.02}) {
                     for (double up : {0.12, 0.16, 0.2, 0.24, 0.28}) {
                        const unsigned dim = setting == 2 ? 3 : 1;
                        auto evaluate = [=](const double *p) {
                           const double x = direction * p[0];
                           if (dim == 1)
                              return BaseLoss(x);
                           const double residual = p[1] - (p[2] * x + 0.1 * x * x);
                           return BaseLoss(x) + residual * residual;
                        };
                        unsigned calls = 0;
                        std::uint64_t hash = 0xcbf29ce484222325ULL;
                        ROOT::Math::Functor loss(
                           [&](const double *p) {
                              ++calls;
                              for (unsigned i = 0; i < dim; ++i) {
                                 std::uint64_t bits;
                                 std::memcpy(&bits, p + i, sizeof(bits));
                                 hash = (hash ^ bits) * 0x100000001b3ULL;
                              }
                              return evaluate(p);
                           },
                           dim);
                        ROOT::Minuit2::Minuit2Minimizer fit(ROOT::Minuit2::kMigrad);
                        fit.SetFunction(loss);
                        fit.SetPrintLevel(-1);
                        fit.SetStrategy(strategy);
                        fit.SetTolerance(0.01);
                        fit.SetErrorDef(up);
                        if (setting == 1)
                           fit.SetLimitedVariable(0, "x", direction * start, step, direction < 0 ? -3. : -1.,
                                                  direction < 0 ? 1. : 3.);
                        else
                           fit.SetVariable(0, "x", direction * start, step);
                        if (setting == 2) {
                           fit.SetVariable(1, "nuisance", 0., 0.01);
                           fit.SetFixedVariable(2, "slope", 0.07);
                        }
                        if (!fit.Minimize()) {
                           std::cout << "seed-failure " << id++ << '\n';
                           continue;
                        }
                        double low, high;
                        const bool ok = fit.GetMinosError(0, low, high, option);
                        if (argc > 1) {
                           ++id;
                           if (ok || !(fit.MinosStatus() & 8))
                              continue;
                           const auto before = calls;
                           const bool again = fit.GetMinosError(0, low, high, option);
                           std::cout << (id - 1) << ' ' << setting << ' ' << strategy << ' ' << option << ' '
                                     << again << ' ' << fit.MinosStatus() << ' ' << direction * fit.X()[0] << ' '
                                     << evaluate(fit.X()) << ' ' << fit.MinValue() << ' ' << fit.NFree() << ' '
                                     << fit.IsFixedVariable(0) << ' ' << (calls - before) << '\n';
                           continue;
                        }
                        std::cout << id++ << ' ' << setting << ' ' << strategy << ' ' << option << ' ' << ok << ' '
                                  << fit.Status() << ' ' << fit.MinosStatus() << ' ' << low << ' ' << high << ' '
                                  << calls << ' ' << hash << ' ' << fit.X()[0] << ' '
                                  << (dim == 1 ? 0. : fit.X()[1]) << ' '
                                  << evaluate(fit.X()) << ' ' << fit.MinValue() << ' ' << fit.NFree() << ' '
                                  << fit.IsFixedVariable(0) << ' ' << fit.Errors()[0] << ' ' << fit.CovMatrix(0, 0)
                                  << ' ' << (dim == 1 || fit.IsFixedVariable(2)) << '\n';
                     }
                  }
               }
            }
         }
      }
   }
}
