#include <Minuit2/MnEigen.h>
#include <Minuit2/MnUserCovariance.h>

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;

namespace {
void measure(const MnUserCovariance &m, double scale, std::vector<double> reference, int design, int trial)
{
   auto actual = MnEigen{}(m);
   std::sort(reference.begin(), reference.end());
   double worst = 0.;
   for (unsigned i = 0; i < reference.size(); ++i) {
      const auto error = std::abs(actual[i] / scale - reference[i]);
      if (!std::isfinite(error))
         worst = std::numeric_limits<double>::infinity();
      else
         worst = std::max(worst, error);
   }
   std::cout << design << ' ' << trial << ' ' << m.Nrow() << ' ' << scale << ' ' << worst;
   for (double value : actual)
      std::cout << ' ' << value / scale;
   std::cout << '\n';
}
} // namespace

int main()
{
   std::cout << std::setprecision(17);
   std::mt19937_64 rnd(47109);
   for (unsigned n : {2, 3, 5, 10, 20, 100}) {
      for (int seed = 0; seed < (n <= 20 ? 64 : 4); ++seed) {
         std::vector<double> u(n);
         double norm = 0.;
         for (double &x : u) {
            x = std::ldexp(double(rnd() >> 11), -52) - 1.;
            norm += x * x;
         }
         const double strength = seed % 2 == 0 ? 0.5 : -0.5;
         for (int power : {-1020, -900, -600, -300, -100, -61, -58, -50, -20, 0, 20, 50, 100, 300, 500, 600, 900, 1020}) {
            const double scale = std::ldexp(1., power);
            const unsigned j = (seed % (n - 1)) + 1;
            for (int design : {0, 1, 2}) {
               MnUserCovariance cov(n);
               std::vector<double> spectrum(n, 1.);
               for (unsigned r = 0; r < n; ++r)
                  cov(r, r) = scale;
               if (design == 0) {
                  cov(j, 0) = strength * scale;
                  spectrum[0] += strength;
                  spectrum[j] -= strength;
               } else if (design == 1) {
                  // Spectrum of I + a u u' / (u' u).
                  for (unsigned r = 0; r < n; ++r)
                     for (unsigned c = 0; c <= r; ++c)
                        cov(r, c) += (strength * u[r] * u[c] / norm) * scale;
                  spectrum[0] += strength;
               } else {
                  // A symmetric tridiagonal Toeplitz matrix in reverse-even ordering.
                  auto perm = [n](unsigned k) { return k % 2 ? n - 1 - k / 2 : k / 2; };
                  for (unsigned r = 1; r < n; ++r)
                     cov(perm(r - 1), perm(r)) = 0.5 * strength * scale;
                  for (unsigned r = 0; r < n; ++r)
                     spectrum[r] += strength * std::cos(std::acos(-1.) * (r + 1) / (n + 1));
               }
               measure(cov, scale, spectrum, design, seed);
            }
         }
      }
   }
   // A diagonal covariance with two very different physical units.
   for (int e = 10; e <= 1020; e += 10) {
      MnUserCovariance mat(3);
      mat(0, 0) = std::ldexp(1., -e);
      mat(1, 1) = 1.;
      mat(2, 2) = std::ldexp(1., e);
      measure(mat, 1., {mat(0, 0), mat(1, 1), mat(2, 2)}, 3, e);
   }
}
