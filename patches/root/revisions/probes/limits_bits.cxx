// Print the internal start value after setting limits on a parameter that had none, for many inputs.
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <random>
#include <vector>

using ROOT::Minuit2::MnUserParameterState;

static void print(const char *what, double v, double e, double lo, double up, const MnUserParameterState &s)
{
   double x = s.IntParameters()[0];
   std::uint64_t bits;
   std::memcpy(&bits, &x, sizeof bits);
   if (std::isnan(x))
      bits = 0x7ff8000000000000ULL; // any NaN
   std::printf("%s v=%a e=%a lo=%a up=%a -> %016llx\n", what, v, e, lo, up, (unsigned long long)bits);
}

int main()
{
   const double nan = std::numeric_limits<double>::quiet_NaN();
   const double inf = std::numeric_limits<double>::infinity();
   std::mt19937_64 rng(1);
   std::uniform_real_distribution<double> u(-5., 5.);
   std::vector<double> special = {nan, inf, -inf, 0., -0., 1., -1., 1e-300, 1e300};
   long n = 0;
   for (int i = 0; i < 200000; ++i) {
      double lo = u(rng), up = u(rng);
      if (lo == up)
         continue;
      if (lo > up)
         std::swap(lo, up); // limits in reverse order are a documented difference
      double e = std::pow(10., u(rng) / 2.);
      double v;
      switch (i % 8) {
      case 0: v = lo; break;
      case 1: v = up; break;
      case 2: v = special[(i / 8) % special.size()]; break;
      case 3: v = std::nextafter(lo, inf); break;
      case 4: v = std::nextafter(up, -inf); break;
      default: v = 2 * u(rng);
      }
      {
         MnUserParameterState s;
         s.Add("x", v, e);
         s.SetLimits(0u, lo, up);
         print("both ", v, e, lo, up, s);
      }
      {
         MnUserParameterState s;
         s.Add("x", v, e);
         s.SetUpperLimit(0u, up);
         print("upper", v, e, lo, up, s);
      }
      {
         MnUserParameterState s;
         s.Add("x", v, e);
         s.SetLowerLimit(0u, lo);
         print("lower", v, e, lo, up, s);
      }
      n += 3;
   }
   std::fprintf(stderr, "%ld cases\n", n);
}
