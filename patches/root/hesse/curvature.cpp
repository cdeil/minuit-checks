#include <Minuit2/FCNBase.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnStrategy.h>
#include <Minuit2/MnUserParameterState.h>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Profile : FCNBase {
   double unit;
   double sign;
   double sigma;
   std::string kind;
   mutable int calls = 0;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const double z = (sign * p[0] / unit - 1.5) / sigma;
      const double y = p.size() > 1 ? (sign * p[1] / unit - 1.) / sigma - 2. * z : 0.;
      const double f = z * z + y * y;
      if (kind == "offset")
         return 1.e6 + f;
      if (kind == "coarse")
         return std::round(1.e3 * f) / 1.e3;
      if (kind == "quartic")
         return f + 0.1 * f * f;
      if (kind == "skew")
         return f * (1. + 0.5 * z + 0.1 * f);
      return f;
   }
};

int main()
{
   std::cout << std::setprecision(10)
             << "model strategy width side unit sigma ratio edm status calls\n";
   for (std::string kind : {"smooth", "pair", "offset", "quartic", "skew", "coarse"}) {
      for (unsigned strategy : {0, 1, 2}) {
         for (double width : {1.e6, 1.e8, 1.e9, 1.e12, 1.e14, 1.e16, 1.e20}) {
            for (double sign : {1., -1.}) {
               for (double unit : {1.e-12, 1., 1.e12}) {
                  for (double sigma : {0.01, 0.1, 1.}) {
                     Profile f;
                     f.kind = kind;
                     f.sign = sign;
                     f.unit = unit;
                     f.sigma = sigma;
                     const double lo = sign > 0. ? 0. : -width * unit;
                     const double hi = sign > 0. ? width * unit : 0.;
                     MnUserParameterState state;
                     state.Add("x", 1.5 * sign * unit, 0.1 * unit * sigma, lo, hi);
                     if (kind == "pair")
                        state.Add("y", sign * unit, 0.1 * unit * sigma, lo, hi);
                     const auto h = MnHesse{MnStrategy(strategy)}(f, state);
                     const double ratio = h.HasCovariance()
                        ? std::sqrt(h.Covariance()(0, 0)) / (unit * sigma)
                        : std::numeric_limits<double>::quiet_NaN();
                     std::cout << kind << ' ' << strategy << ' ' << width << ' ' << sign << ' ' << unit << ' '
                               << sigma << ' ' << ratio << ' ' << h.Edm() << ' ' << h.CovarianceStatus() << ' '
                               << f.calls << '\n';
                  }
               }
            }
         }
      }
   }
}
