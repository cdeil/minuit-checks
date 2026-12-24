// Random fits of functions with a known minimum and a limited precision, one line per fit.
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
   const double eps = argc > 1 ? std::atof(argv[1]) : 1e-7;
   const int nfits = argc > 2 ? std::atoi(argv[2]) : 3000;
   const float omax = argc > 3 ? std::atof(argv[3]) : 4;
   const std::string mode = argc > 4 ? argv[4] : "float";
   const bool single = mode == "float";
   const int strategy = argc > 5 ? std::atoi(argv[5]) : 1;
   const bool follow = argc > 6 && std::string(argv[6]) == "follow";
   const int show = argc > 7 ? std::atoi(argv[7]) : -1; // print the messages of this fit
   const int level = argc > 8 ? std::atoi(argv[8]) : 1;
   MnPrint::SetGlobalLevel(-1);
   std::mt19937 rng(7);
   std::uniform_real_distribution<float> u(0, 1);
   std::printf("fit\tkind\tnpar\toffset\tvalid\tabove\tcalls\tedm\tfval\tlimit\tnfcn\tpull\tabove_min\tminos\tcontour\thesse\tlower\tupper\tvalue0\tallcalls\tcontour_points\n");
   for (int k = 0; k < nfits; ++k) {
      const unsigned n = 2 + k % 3;
      TestFcn fcn;
      fcn.single = single;
      fcn.noise = mode == "noise" ? eps : 0.;
      const float offset = std::pow(10.f, omax * u(rng));
      fcn.offset = mode == "zero" ? 0.f : offset;
      fcn.kind = (k / 3) % 3;
      MnUserParameterState state;
      for (unsigned i = 0; i < n; ++i) {
         fcn.a.push_back(0.5f + 20 * u(rng));
         fcn.c.push_back(-3 + 6 * u(rng));
         fcn.b.push_back(0.5f * u(rng));
         state.Add("p" + std::to_string(i), -3 + 6 * u(rng), 0.1 + u(rng));
      }
      if (eps > 0 && mode != "exact" && mode != "zero")
         state.SetPrecision(eps);
      MnPrint::SetGlobalLevel(k == show ? level : -1);
      MnMigrad migrad(fcn, state, MnStrategy(strategy));
      FunctionMinimum min = migrad();
      const auto &us = min.UserState();
      double pull = 0;
      for (unsigned i = 0; i < n; ++i)
         pull = std::max(pull, std::fabs(us.Value(i) - fcn.c[i]) / us.Error(i));
      int minosOk = -1, contourOk = -1, hesseOk = -1;
      double lower = 0, upper = 0;
      std::string contourPoints = "-";
      if (follow && min.IsValid()) {
         const MinosError me = MnMinos(fcn, min).Minos(0);
         minosOk = me.IsValid();
         lower = me.Lower();
         upper = me.Upper();
         const auto points = MnContours(fcn, min)(0, 1, 8);
         contourOk = points.size() == 8;
         for (const auto &pt : points) {
            std::vector<double> q = us.Params();
            q[0] = pt.first;
            q[1] = pt.second;
            // the other parameters are not known at the contour point: only exact for two parameters
            if (n == 2) {
               char text[32];
               std::snprintf(text, sizeof text, "%.4g", fcn.AboveMinimum(q) - fcn.AboveMinimum(us.Params()));
               contourPoints = (contourPoints == "-" ? "" : contourPoints + ",") + text;
            }
         }
         MnUserParameterState h = MnHesse{}(fcn, us);
         hesseOk = h.IsValid() && h.HasCovariance();
      }
      std::printf("%d\t%d\t%u\t%.6g\t%d\t%d\t%d\t%.6g\t%.9g\t%.6g\t%d\t%.4g\t%.6g\t%d\t%d\t%d\t%.6g\t%.6g\t%.9g\t%ld\t%s\n", k, fcn.kind, n,
                  double(offset), int(min.IsValid()), int(min.IsAboveMaxEdm()), int(min.HasReachedCallLimit()),
                  min.Edm(), min.Fval(), std::fabs(2. * std::sqrt(eps) * min.Fval()), min.NFcn(), pull,
                  fcn.AboveMinimum(us.Params()), minosOk, contourOk, hesseOk, lower, upper, us.Value(0) - fcn.c[0], fcn.calls, contourPoints.c_str());
   }
}
