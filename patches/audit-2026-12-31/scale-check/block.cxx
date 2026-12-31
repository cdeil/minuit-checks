#include <Minuit2/MnEigen.h>
#include <Minuit2/MnUserCovariance.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>

int main()
{
   std::cout << std::setprecision(17);
   for (int e = -900; e <= 900; e += 30) {
      for (int offset = -900; offset <= 900; offset += 30) {
         if (std::abs(e + offset) > 1020)
            continue;
         const double small = std::ldexp(1., e), other = std::ldexp(1., e + offset);
         for (int p = 0; p < 4; ++p) {
            for (int q = p + 1; q < 4; ++q) {
               for (int r = 0; r < 4; ++r) {
                  if (r == p || r == q)
                     continue;
                  ROOT::Minuit2::MnUserCovariance matrix(4);
                  for (int j = 0; j < 4; ++j)
                     matrix(j, j) = j == r ? other : small;
                  matrix(p, q) = 0.5 * small;
                  auto values = ROOT::Minuit2::MnEigen{}(matrix);
                  std::array<double, 4> expected{small, 0.5 * small, 1.5 * small, other};
                  std::sort(expected.begin(), expected.end());
                  bool good = true;
                  for (int j = 0; j < 4; ++j)
                     good &= std::abs(values[j] / expected[j] - 1.) <= 1.e-5;
                  std::cout << e << ' ' << offset << ' ' << p << ' ' << q << ' ' << r << ' ' << good;
                  for (int j = 0; j < 4; ++j)
                     std::cout << ' ' << values[j] / expected[j];
                  std::cout << '\n';
               }
            }
         }
      }
   }
}
