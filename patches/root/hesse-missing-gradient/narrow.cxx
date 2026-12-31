// Two scales, one smooth convex minimum at the origin and exact curvature 2 / width^2.
// A narrow pseudo-Huber contribution is superimposed on a wider quadratic bowl.
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnSimplex.h>
#include <Minuit2/MnPrint.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>

using namespace ROOT::Minuit2;

struct Mixed : FCNBase {
   double width, fraction, radius, offset, quartic;
   mutable int calls = 0, nonfinite = 0;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      double z = x[0] / width;
      double loss = z * z * ((1. - fraction) + fraction * 2. / (1. + std::hypot(1., z / radius)) + quartic * z * z);
      nonfinite += !std::isfinite(loss);
      return offset + loss;
   }
};
int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::mt19937 rng(argc > 2 ? std::atoi(argv[2]) : 1931);
   const auto u = [&] { return (rng() + 0.5) / 4294967296.; };
   const unsigned count = argc > 1 ? std::atoi(argv[1]) : 24000;
   std::puts("id model scale offset center width start step bounds strategy good x old_error before valid cov actual recorded nonfinite exact sd fraction quartic");
   for (unsigned i = 0; i < count; ++i) {
      Mixed f;
      f.width = std::pow(10., 8 * u() - 4);
      f.fraction = 0.05 + 0.9 * u();
      f.radius = std::pow(10., -9 + 12 * u());
      f.offset = std::pow(10., -1 + 13 * u());
      f.quartic = i % 2 ? std::pow(10., -3 + 6 * u()) : 0.;
      const double step = f.width * std::pow(10., -2 + 3 * u());
      if (argc > 3 && i != std::strtoul(argv[3], nullptr, 10)) continue;
      MnUserParameterState st;
      st.Add("x", 0., step);
      auto min = MnSimplex(f, st)();
      const auto x = min.UserState().Value(0);
      const double z = x / f.width;
      const double root = std::hypot(1., z / f.radius);
      const double exact = f.width / std::sqrt(1. - f.fraction + f.fraction / (root * root * root) + 6. * f.quartic * z * z);
      const auto oldError = min.UserState().Error(0);
      const auto before = f.calls;
      const auto good = min.IsValid();
      if (good) MnHesse{MnStrategy{i % 3}}(f, min);
      const auto &s = min.UserState();
      const double sd = s.HasCovariance() ? std::sqrt(s.Covariance()(0, 0)) : -1.;
      std::printf("%u mixed %.17g %.17g 0 %.17g 0 %.17g 0 %u %d %.17g %.17g %d %d %d %d %d %d %.17g %.17g %.17g %.17g\n",
                  i, f.radius, f.offset, f.width, step, i % 3, good, x, oldError, before, min.IsValid(),
                  s.CovarianceStatus(), f.calls - before, min.NFcn() - before, f.nonfinite, exact, sd,
                  f.fraction, f.quartic);
   }
}
