// Two cases with a Hessian supplied by the user, which HESSE computes without function calls.
// 1. Minuit2Minimizer: MIGRAD stops at the call limit, then Hesse() with the same limit, MINOS and a contour.
// 2. MnHesse on a state whose only parameter is fixed.
// Compile with -std=c++17, like the library.
#include "Math/Functor.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnUserParameterState.h"
#include <cstdio>
#include <vector>

using namespace ROOT::Minuit2;

struct Parabola : FCNBase {
   mutable int calls = 0, hessians = 0;
   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      return x[0] * x[0];
   }
   double Up() const override { return 1.; }
   bool HasGradient() const override { return true; }
   bool HasHessian() const override { return true; }
   std::vector<double> Gradient(const std::vector<double> &x) const override { return {2. * x[0]}; }
   std::vector<double> Hessian(const std::vector<double> &) const override
   {
      ++hessians;
      return {2.};
   }
};

int main()
{
   for (int limit : {30, 50, 80, 200}) {
      int calls = 0, hessians = 0;
      ROOT::Math::GradFunctor rosenbrock(
         [&](const double *p) {
            ++calls;
            const double d = p[1] - p[0] * p[0];
            return 100. * d * d + (1. - p[0]) * (1. - p[0]);
         },
         2,
         [](const double *p, double *g) {
            g[0] = 400. * p[0] * (p[0] * p[0] - p[1]) + 2. * (p[0] - 1.);
            g[1] = 200. * (p[1] - p[0] * p[0]);
         });
      Minuit2Minimizer minimizer;
      minimizer.SetPrintLevel(-1);
      minimizer.SetFunction(rosenbrock);
      minimizer.SetHessianFunction([&](std::span<const double> p, double *h) {
         ++hessians;
         h[0] = 1200. * p[0] * p[0] - 400. * p[1] + 2.;
         h[1] = h[2] = -400. * p[0];
         h[3] = 200.;
         return true;
      });
      minimizer.SetVariable(0, "x", -1.2, 0.1);
      minimizer.SetVariable(1, "y", 1., 0.1);
      minimizer.SetMaxFunctionCalls(limit);

      const bool fit = minimizer.Minimize();
      const int status = minimizer.Status();
      calls = hessians = 0;
      const bool hesse = minimizer.Hesse();
      const int hesseCalls = calls, hesseHessians = hessians;
      double low = 0., up = 0.;
      const bool minos = minimizer.GetMinosError(0, low, up);
      unsigned int n = 8;
      double x[8], y[8];
      const bool contour = minimizer.Contour(0, 1, n, x, y);
      std::printf("limit %3d: Minimize %d (status %d), Hesse %d with %d function calls and %d Hessian calls,"
                  " MINOS %d, contour %d\n",
                  limit, fit, status, hesse, hesseCalls, hesseHessians, minos, contour);
   }

   Parabola fcn;
   MnUserParameterState state;
   state.Add("x", 1., 0.1);
   state.Fix("x");
   const MnUserParameterState result = MnHesse()(fcn, state);
   std::printf("MnHesse, all parameters fixed: %d function calls, %d Hessian calls, NFcn() %u, covariance status %d,"
               " EDM %g\n",
               fcn.calls, fcn.hessians, result.NFcn(), result.CovarianceStatus(), result.Edm());
   return 0;
}
