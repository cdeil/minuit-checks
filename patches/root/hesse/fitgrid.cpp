#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameterState.h>
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

struct Bowl : FCNBase {
   double sign;
   double target;
   double sigma;
   bool analytical;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      const double z = (sign * p[0] - target) / sigma;
      const double r = p.size() > 1 ? p[1] - 2. * z : 0.;
      return z * z + r * r;
   }
   bool HasGradient() const override { return analytical; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const double z = (sign * p[0] - target) / sigma;
      if (p.size() == 1)
         return {2. * sign * z / sigma};
      const double r = p[1] - 2. * z;
      return {2. * sign * (z - 2. * r) / sigma, 2. * r};
   }
};

int main()
{
   std::cout << std::setprecision(10)
             << "gradient dim width sign target sigma start fitted excess valid accurate ratio calls\n";
   for (bool analytical : {false, true}) {
      for (int dim : {1, 2}) {
         for (double width : {4., 1.e6, 1.e9, 1.e12, 1.e14, 1.e16}) {
            for (double sign : {1., -1.}) {
               for (double target : {-1., 0., 0.05, 1.5}) {
                  for (double sigma : {0.1, 1.}) {
                     for (double start : {0., 1.e-12, 0.3, 1.5, 3.}) {
                        Bowl f;
                        f.analytical = analytical;
                        f.sign = sign;
                        f.target = target;
                        f.sigma = sigma;
                        const double lo = sign > 0. ? 0. : -width;
                        const double hi = sign > 0. ? width : 0.;
                        MnUserParameterState state;
                        state.Add("x", start * sign, 0.1 * sigma, lo, hi);
                        if (dim == 2)
                           state.Add("y", 1., 0.1);
                        const auto m = MnMigrad(f, state)(1000);
                        const auto &h = m.UserState();
                        const double ratio = h.HasCovariance()
                           ? std::sqrt(h.Covariance()(0, 0)) / sigma
                           : std::numeric_limits<double>::quiet_NaN();
                        const double z0 = std::min(target, 0.) / sigma;
                        std::cout << analytical << ' ' << dim << ' ' << width << ' ' << sign << ' ' << target << ' '
                                  << sigma << ' ' << start << ' ' << h.Value(0) * sign << ' ' << m.Fval() - z0 * z0
                                  << ' ' << m.IsValid() << ' ' << m.HasAccurateCovar() << ' ' << ratio << ' '
                                  << m.NFcn() << '\n';
                     }
                  }
               }
            }
         }
      }
   }
}
