#include <Minuit2/MnEigen.h>
#include <Minuit2/MnUserCovariance.h>

#include <cmath>
#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;
int main()
{
   std::cout << std::setprecision(17);
   for (int power = -1000; power <= 1000; power += 10)
      for (int rel = -1000; rel <= 1000; rel += 10)
         for (int j : {1, 2}) {
            if (std::abs(power + rel) > 1020)
               continue;
            const auto group = std::ldexp(1., power);
            const auto other = std::ldexp(1., rel + power);
            MnUserCovariance cov(3);
            cov(0,0) = cov(j,j) = group;
            cov(3-j,3-j) = other;
            cov(0,j) = group / 2.;
            const auto values = MnEigen{}(cov);
            const auto expected = rel == 0 ? 1. : (rel < 0 ? 0.5 : 1.5);
            const auto ratio = values[1] / group;
            std::cout << power << ' ' << rel << ' ' << j << ' ' << expected << ' ' << ratio << ' '
                      << (std::abs(ratio - expected) < 1.e-5) << '\n';
         }
}
