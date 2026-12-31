#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;

struct Challenge : FCNBase {
   int family = 0;
   bool single = false;
   double offset = 0., up = 1.;
   double c = 1., s = 0.;
   double a = 1., b = 1., k = 1., w = 1.;
   mutable int calls = 0;

   double Up() const override { return up; }

   double Loss(double u, double v) const
   {
      switch (family) {
      case 0:
         return a * u * u * (1. + k * u * u) + b * v * v * (1. + w * v * v);
      case 1: {
         const double r = v - k * u * u;
         return a * u * u + b * r * r;
      }
      case 2:
         return a * u * u + k * u * u / (u * u + w * w) + b * v * v;
      default: {
         const double r = v - k * std::tanh(u);
         return a * u * u + b * r * r;
      }
      }
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const double y = offset + up * Loss(c * p[0] + s * p[1], -s * p[0] + c * p[1]);
      return single ? float(y) : y;
   }

   double Radius(double u, double v) const
   {
      if (family == 2)
         return std::sqrt((a + k / (w * w)) * u * u + b * v * v);
      if (family == 3)
         v -= k * u;
      return std::sqrt(a * u * u + b * v * v);
   }
};

int main(int argc, char **argv)
{
   if (argc != 5)
      return 2;
   const int count = std::atoi(argv[1]);
   const unsigned strategy = std::atoi(argv[2]);
   const int mode = std::atoi(argv[3]); // 0 double, 1 float, 2 double at moderate offsets
   const unsigned seed = std::strtoul(argv[4], nullptr, 10);
   std::mt19937 rng(seed);
   auto draw = [&]() { return std::ldexp(double(rng()), -32); };
   MnPrint::SetGlobalLevel(-1);
   std::puts("id\tfamily\tvalid\tabove\tlimit\tnfcn\tobserved\tgap\tradius\tedm\tprecision\toffset\tup\tcovariance\tx\ty\ta\tb\tk\tw\tc\ts\tx0\ty0\tex0\tey0\tex\tey\tcxx\tcxy\tcyy");
   for (int i = 0; i < count; ++i) {
      Challenge f;
      f.family = i % 4;
      f.single = mode == 1;
      f.up = std::exp2(4. * draw() - 2.);
      const double logOffset = mode == 0 ? 6. + 6. * draw() : (mode == 1 ? 1. + 3. * draw() : 4. + 3. * draw());
      f.offset = f.up * std::pow(10., logOffset);
      const double angle = 6.283185307179586 * draw();
      f.c = std::cos(angle);
      f.s = std::sin(angle);
      f.a = std::pow(10., 2. * draw() - 1.);
      f.b = std::pow(10., 5. * draw() - 1.);
      f.k = std::pow(10., 4. * draw() - 2.);
      f.w = std::pow(10., 4. * draw() - (f.family == 2 ? 5. : 2.));
      const double u0 = 6. * draw() - 3.;
      const double v0 = 6. * draw() - 3.;
      const double x0 = f.c * u0 - f.s * v0;
      const double y0 = f.s * u0 + f.c * v0;
      const double ex0 = std::pow(10., 2. * draw() - 1.5);
      const double ey0 = std::pow(10., 2. * draw() - 1.5);
      MnUserParameterState state;
      state.Add("x", x0, ex0);
      state.Add("y", y0, ey0);
      if (f.single)
         state.SetPrecision(1e-7);
      const auto &fit = MnMigrad(f, state, MnStrategy(strategy))();
      const auto &user = fit.UserState();
      const double x = user.Value(0), y = user.Value(1);
      const double u = f.c * x + f.s * y, v = -f.s * x + f.c * y;
      double cxx = std::nan(""), cxy = std::nan(""), cyy = std::nan("");
      if (user.HasCovariance()) {
         cxx = user.Covariance()(0, 0);
         cxy = user.Covariance()(0, 1);
         cyy = user.Covariance()(1, 1);
      }
      std::printf("%d\t%d\t%d\t%d\t%d\t%d\t%d", i, f.family, int(fit.IsValid()), int(fit.IsAboveMaxEdm()),
                  int(fit.HasReachedCallLimit()), fit.NFcn(), f.calls);
      std::printf("\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%d", f.Loss(u, v), f.Radius(u, v),
                  fit.Edm() / f.up, state.Precision().Eps(), f.offset, f.up, user.CovarianceStatus());
      std::printf("\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g", x, y, f.a, f.b, f.k, f.w, f.c, f.s);
      std::printf("\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\n", x0, y0, ex0, ey0,
                  user.Error(0), user.Error(1), cxx, cxy, cyy);
   }
}
