#include <Minuit2/FCNAdapter.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>

#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

namespace {

void Run(const char *label, double scale, double target, bool limited, bool g2, bool hessian, bool decline)
{
   unsigned nFCN = 0, nGrad = 0, nG2 = 0, nHessian = 0;
   FCNAdapter fcn([&](const double *p) {
      ++nFCN;
      const double u = p[0] / scale - target;
      return u * u;
   });
   fcn.SetGradientFunction([&](const double *p, double *g) {
      ++nGrad;
      g[0] = 2. * (p[0] / scale - target) / scale;
   });
   const double curvature = (2. / scale) / scale;
   if (g2) {
      fcn.SetG2Function([&](const std::vector<double> &) {
         ++nG2;
         return std::vector<double>{curvature};
      });
   }
   if (hessian) {
      fcn.SetHessianFunction([&](const std::vector<double> &, double *h) {
         ++nHessian;
         if (decline)
            return false;
         h[0] = curvature;
         return true;
      });
   }

   MnUserParameterState state;
   if (limited)
      state.Add("x", 0., 0.1 * scale, -3. * scale, 3. * scale);
   else
      state.Add("x", 0., 0.1 * scale);
   const auto result = MnMigrad(fcn, state, MnStrategy{0})(0, 1.e-4);
   std::cout << label << " valid=" << result.IsValid() << " x/scale=" << result.UserState().Value(0) / scale
             << " F=" << result.Fval() << " EDM=" << result.Edm() << " seed G2=" << result.Seed().Gradient().G2()(0)
             << " reported FCN=" << result.NFcn() << " actual FCN=" << nFCN << " Grad=" << nGrad << " G2=" << nG2
             << " Hessian=" << nHessian << '\n';
}

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(15);
   Run("large-scale G2", 6.e153, 0.3, true, true, false, false);
   Run("large-scale full Hessian", 6.e153, 0.3, true, false, true, false);
   Run("declined Hessian", 1.e4, 0.5, false, false, true, true);
   Run("no Hessian", 1.e4, 0.5, false, false, false, false);
}
