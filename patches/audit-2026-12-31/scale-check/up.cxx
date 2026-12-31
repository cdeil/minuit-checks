#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnUserParameterState.h>

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>

using namespace ROOT::Minuit2;
namespace {
struct Bowl final : FCNBase {
   double k, rho;
   mutable int calls = 0;
   Bowl(double k, double rho) : k(k), rho(rho) {}
   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      return k * (x[0] * x[0] + x[1] * x[1] + 2. * rho * x[0] * x[1]);
   }
   double Up() const override { return 1.; }
   bool HasGradient() const override { return true; }
   std::vector<double> Gradient(const std::vector<double> &x) const override
   {
      return {2. * k * (x[0] + rho * x[1]), 2. * k * (x[1] + rho * x[0])};
   }
   bool HasHessian() const override { return true; }
   std::vector<double> Hessian(const std::vector<double> &) const override
   {
      return {2. * k, 2. * k * rho, 2. * k * rho, 2. * k};
   }
};
}
int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   const auto big = std::numeric_limits<double>::max();
   for (int exponent = 2; exponent <= 44; exponent += 2)
      for (int r = -12; r <= 12; ++r)
         for (unsigned strategy = 0; strategy <= 2; ++strategy) {
            const double k = std::ldexp(1., exponent);
            const double rho = r / 16.;
            Bowl fcn(k, rho);
            MnUserParameterState state;
            state.Add("x", 0., 0.125);
            state.Add("y", 0., 0.125);
            auto min = MnMigrad(fcn, state, MnStrategy{strategy})();
            const auto used = fcn.calls;
            for (double up : {1., 0.125, 1.e-70, 1.e+70, big / 2, std::nextafter(big / 2, big),
                              1.e+308, big, 1.}) {
               min.SetErrorDef(up);
               const auto &s = min.UserState();
               const auto &cov = s.Covariance();
               const double var = (up / k) / (1. - rho * rho);
               const double sigma = std::sqrt(var);
               double worst = 0.;
               for (double delta : {cov(0, 0) / var - 1., cov(1, 1) / var - 1., cov(0, 1) / var + rho,
                                    s.Error(0) / sigma - 1., s.Error(1) / sigma - 1.})
                  worst = std::isfinite(delta) ? std::max(worst, std::abs(delta)) : big;
               std::cout << exponent << ' ' << r << ' ' << strategy << ' ' << up << ' ' << min.IsValid() << ' '
                         << s.CovarianceStatus() << ' ' << fcn.calls << ' ' << used << ' ' << worst << ' '
                         << s.Error(0) << ' ' << cov(0, 0) << ' ' << cov(0, 1) << '\n';
            }
         }
}
