// Scalar SIMPLEX followed by HESSE. The exact curvature is evaluated where SIMPLEX stopped.
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnSimplex.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

using namespace ROOT::Minuit2;

struct Shape : FCNBase {
   double center, width, offset, scale;
   unsigned int model;
   mutable int calls = 0, nonfinite = 0;
   double Up() const override { return 1.; }
   struct Eval { double value, gradient, hessian; };
   Eval Evaluate(double x) const
   {
      const auto z = (x - center) / width;
      const auto s = scale * z;
      if (model == 0)
         return {z * z, 2 * z, 2};
      if (model == 1)
         return {z * z * (1 + s + s * s), z * (2 + 3 * s + 4 * s * s), 2 + 6 * s + 12 * s * s};
      const double r = std::hypot(1., s);
      return {2 * z * z / (1 + r), 2 * z / r, 2 / (r * r * r)};
   }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const double y = offset + Evaluate(p[0]).value;
      nonfinite += !(std::isfinite(p[0]) && std::isfinite(y));
      return y;
   }
};

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::puts("id model scale offset center width start step bounds strategy good x old_error before valid cov actual recorded nonfinite exact sd");
   unsigned int id = 0;
   for (unsigned model : {0, 1, 2}) {
      for (double scale : {0.1, 1., 10., 100.}) {
         if (!model && scale != 0.1)
            continue;
         for (double offset : {0., 1., 1.e4, 1.e8, 1.e12})
         for (double origin : {0., 1.e-6, -1., 1.e5})
         for (double width : {1.e-5, 1., 1.e5})
         for (double start : {0., 0.3, -1., 3.})
         for (double step : {0.01, 0.2, 1., 5.})
         for (bool bounds : {false, true})
         for (unsigned strategy : {0u, 1u, 2u}) {
            if (argc > 1 && id != std::strtoul(argv[1], nullptr, 10)) { ++id; continue; }
            Shape f;
            f.model = model;
            f.scale = scale;
            f.width = width;
            f.center = origin * width;
            f.offset = offset;
            MnUserParameterState state;
            state.Add("x", f.center + start * width, step * width);
            if (bounds) state.SetLimits(0, f.center - 10. * width, f.center + 10. * width);
            auto min = MnSimplex(f, state)();
            auto x = min.UserState().Value(0);
            auto z = (x - f.center) / width;
            auto at = f.Evaluate(x);
            const double curv = at.hessian - (bounds ? z * at.gradient / (100. - z * z) : 0.);
            const double ref = width * std::sqrt(2. / curv);
            const double initial = min.UserState().Error(0);
            const auto before = f.calls;
            const bool good = min.IsValid();
            if (good) MnHesse{MnStrategy{strategy}}(f, min);
            const auto &s = min.UserState();
            const auto sd = s.HasCovariance() ? std::sqrt(s.Covariance()(0, 0)) : -1.;
            std::printf("%u %u %g %g %g %g %g %g %d %u %d %.17g %.17g %d %d %d %d %d %d %.17g %.17g\n", id++,
                        model, scale, offset, f.center, width, start, step, bounds, strategy, good, x, initial, before,
                        min.IsValid(), s.CovarianceStatus(), f.calls - before, min.NFcn() - before, f.nonfinite, ref, sd);
         }
      }
   }
}
