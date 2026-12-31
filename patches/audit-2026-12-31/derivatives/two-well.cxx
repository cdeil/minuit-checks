#include <Minuit2/FCNAdapter.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>

#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

namespace {

constexpr double kRho = 0.35;

double Loss(double x, double y)
{
   const double well = x * x - 1.;
   const double pull = y - kRho * x;
   return well * well + pull * pull;
}

void Run(double sx, double sy, double offset, double startX, double startY, bool limits, unsigned strategy, int type)
{
   unsigned nFCN = 0, nGrad = 0, nG2 = 0, nHessian = 0;
   FCNAdapter fcn([&](const double *p) {
      ++nFCN;
      return offset + Loss(p[0] / sx, p[1] / sy);
   });
   fcn.SetGradientFunction([&](const double *p, double *d) {
      ++nGrad;
      const double x = p[0] / sx, y = p[1] / sy;
      const double pull = y - kRho * x;
      d[0] = (4. * x * (x * x - 1.) - 2. * kRho * pull) / sx;
      d[1] = 2. * pull / sy;
   });
   if (type == 1 || type == 3) {
      fcn.SetG2Function([&](const std::vector<double> &p) {
         ++nG2;
         const double x = p[0] / sx;
         const double xx = 12. * x * x - 4. + 2. * kRho * kRho;
         return std::vector<double>{(xx / sx) / sx, (2. / sy) / sy};
      });
   }
   if (type == 2 || type == 3) {
      fcn.SetHessianFunction([&](const std::vector<double> &, double *) {
         ++nHessian;
         return false;
      });
   }
   MnUserParameterState state;
   if (limits) {
      state.Add("x", startX * sx, 0.1 * sx, -3. * sx, 3. * sx);
      state.Add("y", startY * sy, 0.1 * sy, -3. * sy, 3. * sy);
   } else {
      state.Add("x", startX * sx, 0.1 * sx);
      state.Add("y", startY * sy, 0.1 * sy);
   }

   const auto result = MnMigrad(fcn, state, MnStrategy{strategy})(0, 1.e-4);
   const double x = result.UserState().Value("x") / sx;
   const double y = result.UserState().Value("y") / sy;
   std::cout << sx << ',' << sy << ',' << offset << ',' << startX << ',' << startY << ',' << limits << ',' << strategy
             << ',' << type << ',' << result.IsValid() << ',' << Loss(x, y) << ',' << x << ',' << y << ','
             << result.UserState().CovarianceStatus() << ',' << nFCN << ',' << nGrad << ',' << nG2 << ',' << nHessian
             << '\n';
}

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   std::cout << "sx,sy,offset,start_x,start_y,limits,strategy,derivatives,valid,excess,x,y,cov_status,fcn,grad,g2,hessian\n";
   for (double sx : {1.e-4, 1., 1.e4, 6.e153})
      for (double sy : {0.01, 1.})
         for (double offset : {0., 1.e3})
            for (double startX : {-2.65, -1.31, -1.e-4, 0., 3.e-4, 1.2, 2.5})
               for (double startY : {-2., -0.5, 0., 0.6, 2.4})
                  for (bool limits : {false, true})
                     for (unsigned strategy : {0, 1, 2})
                        for (int type : {0, 1, 2, 3})
                           Run(sx, sy, offset, startX, startY, limits, strategy, type);
}
