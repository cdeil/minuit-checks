#include <Math/Functor.h>
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/Minuit2Minimizer.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>

#include <iostream>

using namespace ROOT::Minuit2;

namespace {

struct FixedBowl : FCNBase {
   double scale{};
   mutable unsigned int calls{};
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      double result = 0.;
      for (double value : p)
         result += scale * value * value;
      return result;
   }
};

void AllFixed()
{
   unsigned int fits = 0, calls = 0, accurateTotals = 0;
   for (unsigned int n : {1u, 2u, 3u, 4u, 5u, 6u})
      for (double scale : {0.01, 0.1, 1., 10., 100.})
         for (int location = -5; location < 5; ++location)
            for (bool allConstants : {false, true}) {
               FixedBowl fcn;
               fcn.scale = scale;
               MnUserParameterState state;
               for (unsigned int i = 0; i < n; ++i) {
                  const auto name = "p" + std::to_string(i);
                  const double value = 0.1 * (static_cast<double>(i) + location);
                  if ((i % 2 == 0) && !allConstants) {
                     state.Add(name, value, 0.1, value - 1., value + 1.);
                     state.Fix(name);
                  } else {
                     state.Add(name, value);
                  }
               }

               MnMigrad migrad(fcn, state);
               for (unsigned int repeat = 0; repeat < 3; ++repeat) {
                  auto min = migrad();
                  std::cout << fits << ' ' << repeat << ' ' << min.IsValid() << ' ' << min.NFcn() << ' '
                            << min.Fval() << ' ' << min.Edm() << ' ' << fcn.calls;
                  for (double value : min.UserState().Params())
                     std::cout << ' ' << value;
                  std::cout << '\n';
                  accurateTotals += migrad.NumOfCalls() == fcn.calls;
               }
               calls += fcn.calls;
               ++fits;
            }
   std::cerr << "fixed cases " << fits << " actual objective calls " << calls
             << " accurate application totals " << accurateTotals << '\n';
}

void HesseStatus()
{
   unsigned int fits = 0, valid = 0, flatAs100 = 0, flatAs300 = 0, budgetAs300 = 0;
   for (unsigned int n : {2u, 3u, 4u, 5u, 6u})
      for (double scale : {0.01, 0.1, 1., 10., 100.})
         for (int location = -4; location < 4; ++location)
            for (int scenario : {0, 1, 2}) {
               unsigned int calls = 0;
               ROOT::Math::Functor fcn(
                  [&](const double *p) {
                     ++calls;
                     double result = 0.;
                     for (unsigned int i = 0; i < n - (scenario == 1); ++i) {
                        const double pull = p[i] - (i + 1) * 0.1 * location;
                        result += scale * (i + 1) * pull * pull;
                     }
                     return result;
                  },
                  n);
               Minuit2Minimizer min;
               min.SetPrintLevel(-1);
               min.SetFunction(fcn);
               min.SetStrategy(0);
               for (unsigned int i = 0; i < n; ++i) {
                  const auto name = "p" + std::to_string(i);
                  min.SetLimitedVariable(i, name, 0.1, 0.1, -10., 10.);
               }
               const bool migrated = min.Minimize();
               const auto priorStatus = min.Status();
               if (scenario == 2)
                  min.SetMaxFunctionCalls(1);
               const bool hes = min.Hesse();
               valid += hes;
               flatAs100 += scenario == 1 && !hes && min.Status() - priorStatus == 100;
               flatAs300 += scenario == 1 && !hes && min.Status() - priorStatus == 300;
               budgetAs300 += scenario == 2 && !hes && min.Status() - priorStatus == 300;

               std::cout << fits++ << ' ' << scenario << ' ' << migrated << ' ' << hes << ' ' << priorStatus << ' '
                         << min.CovMatrixStatus() << ' ' << calls << ' ' << min.NCalls() << ' '
                         << min.MinValue() << ' ' << min.Edm();
               for (unsigned int i = 0; i < n; ++i)
                  std::cout << ' ' << min.X()[i] << ' ' << min.Errors()[i];
               for (unsigned int i = 0; i < n; ++i)
                  for (unsigned int j = 0; j <= i; ++j)
                     std::cout << ' ' << min.CovMatrix(i, j);
               std::cout << '\n';
            }
   std::cerr << "HESSE wrapper cases " << fits << " valid " << valid << " flat status 100 " << flatAs100
             << " flat status 300 " << flatAs300 << " budget status 300 " << budgetAs300 << '\n';
}

void MinosStatus()
{
   unsigned int fits = 0, clipped = 0, statusAfterSkipZero = 0;
   for (double center : {0.01, 0.05, 0.1, 0.2})
      for (double scale : {0.1, 0.25, 0.5, 1., 2.})
         for (double yScale : {0.1, 0.5, 1., 3., 10.})
            for (double start : {0.05, 0.1, 0.4, 1.}) {
               ROOT::Math::Functor fcn(
                  [&](const double *p) {
                     const double pull = p[0] - center;
                     return scale * pull * pull + yScale * p[1] * p[1];
                  },
                  2);
               Minuit2Minimizer min;
               min.SetPrintLevel(-1);
               min.SetFunction(fcn);
               min.SetLowerLimitedVariable(0, "x", start, 0.1, 0.);
               min.SetVariable(1, "y", 0.3, 0.1);
               const bool migrated = min.Minimize();
               double low = 0., high = 0.;
               const bool valid = min.GetMinosError(0, low, high);
               clipped += valid && min.MinosStatus() == 16;
               std::cout << fits++ << " M " << migrated << ' ' << valid << ' ' << min.MinosStatus()
                         << ' ' << min.Status() << ' ' << low << ' ' << high;
               min.FixVariable(0);
               const bool skipped = !min.GetMinosError(0, low, high);
               statusAfterSkipZero += skipped && min.MinosStatus() == 0;
               std::cout << ' ' << skipped << ' ' << min.Status() << ' ' << low << ' ' << high << '\n';
            }
   std::cerr << "MINOS wrapper cases " << fits << " valid clipped " << clipped << " cleared status after skipped call "
             << statusAfterSkipZero << '\n';
}

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::hexfloat;
   AllFixed();
   HesseStatus();
   MinosStatus();
}
