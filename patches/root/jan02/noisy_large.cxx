// Large function values with more noise than Minuit2 assumes: the case that shorter derivative steps can make worse.
//
// The function is offset + S(p), where S has a known minimum and covariance, times (1 + noise * u), with u in [-1, 1]
// from a hash of the parameters. The precision stays at its default. One line per noise in units of Up and per shape.
// Columns per strategy: valid and within 0.01 Up of the minimum, and in addition errors within 10% after HESSE.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <random>
#include <string>
using namespace ROOT::Minuit2;
struct Fcn : FCNBase {
   int shape = 0;
   double offset = 0, noise = 0;
   std::vector<double> a, c;
   double Up() const override { return 1.; }
   double exact(const std::vector<double> &p) const
   {
      double s = 0;
      for (size_t i = 0; i < p.size(); ++i) {
         const double z = (p[i] - c[i]) * a[i]; // in errors
         if (shape == 0)
            s += z * z;
         else if (shape == 1)
            s += z * z + 0.05 * z * z * z * z;
         else // a Poisson likelihood with 25 counts, z = (rate - 25) / 5, extended smoothly to negative rates
            s += z > -4.5 ? 2 * (5 * z - 25 * std::log1p(z / 5)) : 2 * (-22.5 + 25 * std::log(10.)) - 45 * (z + 4.5);
         if (i + 1 < p.size())
            s += 0.5 * z * (p[i + 1] - c[i + 1]) * a[i + 1];
      }
      return s;
   }
   double operator()(const std::vector<double> &p) const override
   {
      std::uint64_t h = 1469598103934665603ull;
      for (double x : p) {
         std::uint64_t bits;
         std::memcpy(&bits, &x, sizeof bits);
         h = (h ^ bits) * 1099511628211ull;
         h ^= h >> 29;
      }
      return offset + exact(p) + noise * (2. * double(h >> 11) / 9007199254740992. - 1.);
   }
};
int main(int argc, char **argv)
{
   const int fits = argc > 1 ? std::atoi(argv[1]) : 300;
   const bool limits = argc > 2; // two-sided limits 6 to 8 errors away, on every other parameter a lower limit only
   MnPrint::SetGlobalLevel(-1);
   std::printf("shape\toffset\tnoise\tfits\tmin0\terr0\tmin1\terr1\tmin2\terr2\n");
   for (int shape : {0, 1, 2})
      for (double offset : {1e4, 1e6, 1e8, 1e10})
         for (double noise : {0., 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1}) {
            if (offset * 2.2e-16 > noise && noise > 0)
               continue;
            std::printf("%d\t%.0e\t%.0e\t%d", shape, offset, noise, fits);
            for (unsigned strategy : {0u, 1u, 2u}) {
               std::mt19937 rng(5);
               auto uni = [&](double lo, double hi) { return lo + (hi - lo) * (rng() / 4294967296.); };
               int good = 0, errors = 0;
               for (int k = 0; k < fits; ++k) {
                  Fcn f;
                  f.shape = shape;
                  f.offset = offset;
                  f.noise = noise;
                  const unsigned n = 1 + k % 4;
                  MnUserParameterState st;
                  for (unsigned i = 0; i < n; ++i) {
                     f.a.push_back(std::pow(10., uni(-2, 2)));
                     f.c.push_back(uni(-3, 3));
                     const std::string name = "p" + std::to_string(i);
                     st.Add(name, f.c[i] + uni(-4, 4) / f.a[i], uni(0.1, 1) / f.a[i]);
                     if (limits && i % 2 == 0)
                        st.SetLimits(name, f.c[i] - 6 / f.a[i], f.c[i] + 8 / f.a[i]);
                     else if (limits)
                        st.SetLowerLimit(name, f.c[i] - 6 / f.a[i]);
                  }
                  // covariance of the tridiagonal matrix 1, 0.25 for Up = 1
                  std::vector<double> l(n), r(n);
                  for (unsigned i = 0; i < n; ++i)
                     l[i] = 1. - (i ? 0.0625 / l[i - 1] : 0.);
                  for (int i = n - 1; i >= 0; --i)
                     r[i] = 1. - (i + 1 < int(n) ? 0.0625 / r[i + 1] : 0.);
                  FunctionMinimum min = MnMigrad(f, st, MnStrategy(strategy))();
                  const bool ok = min.IsValid() && f.exact(min.UserState().Params()) < 0.01;
                  good += ok;
                  MnHesse{}(f, min);
                  bool fine = ok && min.HasAccurateCovar() && min.UserState().HasCovariance();
                  for (unsigned i = 0; fine && i < n; ++i) {
                     const double e = std::sqrt(min.UserState().Covariance()(i, i)) * f.a[i] * std::sqrt(l[i] + r[i] - 1.);
                     fine = fine && std::fabs(e - 1) < 0.1;
                  }
                  errors += fine;
               }
               std::printf("\t%d\t%d", good, errors);
            }
            std::printf("\n");
         }
}
