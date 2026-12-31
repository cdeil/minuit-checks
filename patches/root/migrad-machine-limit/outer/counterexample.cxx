#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string_view>
#include <vector>

using namespace ROOT::Minuit2;

struct Well : FCNBase {
   static constexpr double a = 0.01, b = 50., w = 1.e-5;
   double offset = 50000.;
   bool analytic = false;

   double Up() const override { return 1.; }
   bool HasGradient() const override { return analytic; }
   bool HasHessian() const override { return analytic; }
   bool HasG2() const override { return analytic; }

   double Gap(double x) const
   {
      const double x2 = x * x;
      return a * x2 + b * x2 / (x2 + w * w);
   }

   double Curvature(double x) const
   {
      const double x2 = x * x, w2 = w * w, sum = x2 + w2;
      return 2. * a + 2. * b * w2 * (w2 - 3. * x2) / (sum * sum * sum);
   }

   std::vector<double> Gradient(const std::vector<double> &x) const override
   {
      const double sum = x[0] * x[0] + w * w;
      return {2. * x[0] * (a + b * w * w / (sum * sum))};
   }

   std::vector<double> G2(const std::vector<double> &x) const override { return {Curvature(x[0])}; }
   std::vector<double> Hessian(const std::vector<double> &x) const override { return G2(x); }

   double operator()(const std::vector<double> &x) const override { return offset + Gap(x[0]); }
};

double CentralCurvature(const Well &f, double x, double step)
{
   const double center = f({x});
   return ((f({x + step}) - center) + (f({x - step}) - center)) / (step * step);
}

int main(int argc, char **argv)
{
   if (argc > 1)
      MnPrint::SetGlobalLevel(std::atoi(argv[1]));
   else
      MnPrint::SetGlobalLevel(-1);

   Well f;
   if (argc > 2)
      f.offset = std::atof(argv[2]);
   if (argc > 3)
      f.analytic = std::string_view(argv[3]) == "analytic";
   MnUserParameterState state;
   state.Add("x", 0.05, 0.01);
   const auto fit = MnMigrad(f, state, MnStrategy(2))();
   const auto &user = fit.UserState();
   const double x = user.Value(0);
   std::puts("valid\tabove\tnfcn\tcovariance\tmachine_limit\tedm\tgap\tx\terror\tgradient\tcurvature\t"
             "central_curvature_1e-4\tcentral_curvature_5e-5");
   std::printf("%d\t%d\t%d\t%d\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\n",
               int(fit.IsValid()), int(fit.IsAboveMaxEdm()), fit.NFcn(), user.CovarianceStatus(),
               state.Precision().Eps2() * fit.Fval(), fit.Edm(), f.Gap(x), x, user.Error(0), f.Gradient({x})[0],
               f.Curvature(x), CentralCurvature(f, x, 1.e-4), CentralCurvature(f, x, 5.e-5));
}
