// The corpus of machine_limit.cxx with limits on the parameters: random fits of functions with a known minimum and a limited precision, one line per fit.
//
// usage: machine_limit <precision> <fits> <log10 of the largest offset> <float|noise|exact|zero> <strategy> [follow|only] [fit to print] [print level]
//
// "float" computes the function in single precision. "noise" computes it in double precision and multiplies
// it by 1 + precision * u, with u in [-1, 1] taken from a hash of the parameter values, so that the same
// point always gives the same value. "exact" computes it in double precision and leaves the precision of
// Minuit2 at its default. "zero" is "exact" for the same functions without the offset: the reference for large
// function values. With "follow", each valid fit is followed by MINOS, a contour and HESSE. The last column lists,
// for fits with two parameters, the function at each contour point above its value at the minimum, without the offset.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct TestFcn : FCNBase {
   std::vector<float> a, c, b;
   float offset = 0;
   int kind = 0; // 0 quadratic, 1 quartic, 2 Rosenbrock-like
   bool single = true;
   double noise = 0;
   mutable long calls = 0;

   template <class T>
   T Value(const std::vector<double> &p) const
   {
      T s = offset;
      const unsigned n = p.size();
      for (unsigned i = 0; i < n; ++i) {
         T d = T(p[i]) - c[i];
         s += a[i] * d * d;
         if (kind == 1)
            s += T(0.1f) * a[i] * d * d * d * d;
         if (i + 1 < n) {
            T e = T(p[i + 1]) - c[i + 1];
            s += kind == 2 ? 10 * b[i] * (e - d * d) * (e - d * d) : b[i] * d * e;
         }
      }
      return s;
   }
   // what the function is above its minimum, without rounding of the offset
   double AboveMinimum(const std::vector<double> &p) const
   {
      TestFcn exact = *this;
      exact.offset = 0;
      return exact.Value<double>(p);
   }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      if (single)
         return Value<float>(p);
      std::uint64_t h = 1469598103934665603ull;
      for (double x : p) {
         std::uint64_t bits;
         std::memcpy(&bits, &x, sizeof bits);
         h = (h ^ bits) * 1099511628211ull;
         h ^= h >> 29;
      }
      const double u = 2. * double(h >> 11) / 9007199254740992. - 1.;
      return Value<double>(p) * (1. + noise * u);
   }
   double Up() const override { return 1.; }
};

int main(int argc, char **argv)
{
   // usage: corpus_box MODE(float|noise|exact) PRECISION LOG10_OFFSET STRATEGY(0-2) FITS
   if (argc != 6) {
      std::fprintf(stderr, "wrong number of arguments\n");
      return 2;
   }
   const std::string mode = argv[1];
   char *e1, *e2, *e3, *e4;
   const double eps = std::strtod(argv[2], &e1);
   const float omax = std::strtof(argv[3], &e2);
   const long strategy = std::strtol(argv[4], &e3, 10), nfits = std::strtol(argv[5], &e4, 10);
   if (*e1 || *e2 || *e3 || *e4 || (mode != "float" && mode != "noise" && mode != "exact") || !(eps > 0 && eps < 1) ||
       !(omax >= 0 && omax <= 12) || strategy < 0 || strategy > 2 || nfits < 1 || nfits > 1000000) {
      std::fprintf(stderr, "invalid argument\n");
      return 2;
   }
   MnPrint::SetGlobalLevel(-1);
   std::mt19937 rng(7), box(11);
   std::uniform_real_distribution<float> u(0, 1);
   for (long k = 0; k < nfits; ++k) {
      const unsigned n = 2 + k % 3;
      TestFcn fcn;
      fcn.single = mode == "float";
      fcn.noise = mode == "noise" ? eps : 0.;
      fcn.offset = std::pow(10.f, omax * u(rng));
      fcn.kind = (k / 3) % 3;
      MnUserParameterState state;
      for (unsigned i = 0; i < n; ++i) {
         fcn.a.push_back(0.5f + 20 * u(rng));
         fcn.c.push_back(-3 + 6 * u(rng));
         fcn.b.push_back(0.5f * u(rng));
         const double start = -3 + 6 * u(rng), step = 0.1 + u(rng);
         state.Add("p" + std::to_string(i), start, step);
         // none, lower, upper or both limits. The start is inside, or on the limit in one of four cases.
         const int type = int(4 * u(box));
         const double lo = start - (u(box) < 0.25 ? 0. : 4. * u(box)), up = start + 0.01 + (u(box) < 0.25 ? 0. : 4. * u(box));
         if (type == 1)
            state.SetLowerLimit(i, lo);
         else if (type == 2)
            state.SetUpperLimit(i, up);
         else if (type == 3)
            state.SetLimits(i, lo, up);
      }
      if (mode != "exact")
         state.SetPrecision(eps);
      const FunctionMinimum min = MnMigrad(fcn, state, MnStrategy(unsigned(strategy)))();
      const auto x = min.UserState().Params();
      std::printf("%ld %d %d %ld %d %.17g %a\n", k, fcn.kind, int(min.IsValid()), fcn.calls, min.NFcn(), fcn.AboveMinimum(x), min.Edm());
   }
}
