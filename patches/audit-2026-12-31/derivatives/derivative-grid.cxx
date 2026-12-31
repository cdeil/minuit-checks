#include <Minuit2/AnalyticalGradientCalculator.h>
#include <Minuit2/FCNAdapter.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <string_view>

using namespace ROOT::Minuit2;

namespace {

constexpr double kXTarget = 0.3;
constexpr double kYTarget = -0.15;
constexpr double kRho = 0.4;

struct Calls {
   unsigned fcn = 0;
   unsigned grad = 0;
   unsigned g2 = 0;
   unsigned hessian = 0;
};

struct Model {
   double sx;
   double sy;
   double quartic;
   double offset;

   // p0 is constant and p2 is fixed. Their different, nonzero couplings
   // ensure that accidentally moving either one changes the free solution.
   double X(const double *p) const { return p[1] / sx - kXTarget - (p[2] - 0.25); }
   double Y(const double *p) const { return p[3] / sy - kYTarget - (p[0] - 0.6); }
   double Loss(double x, double y) const
   {
      return (x + kRho * y) * (x + kRho * y) + (2. - kRho * kRho) * y * y +
             quartic * (x * x * x * x + y * y * y * y);
   }
   double Hxx(double x) const { return 2. + 12. * quartic * x * x; }
   double Hyy(double y) const { return 4. + 12. * quartic * y * y; }

   FCNAdapter Objective(int derivatives, Calls &calls) const
   {
      FCNAdapter fcn([&](const double *p) {
         ++calls.fcn;
         return offset + Loss(X(p), Y(p));
      });
      if (derivatives > 0) {
         fcn.SetGradientFunction([&](const double *p, double *g) {
            ++calls.grad;
            const double x = X(p), y = Y(p);
            const double gx = 2. * x + 2. * kRho * y + 4. * quartic * x * x * x;
            const double gy = 4. * y + 2. * kRho * x + 4. * quartic * y * y * y;
            g[0] = -gy;
            g[1] = gx / sx;
            g[2] = -gx;
            g[3] = gy / sy;
         });
      }
      if (derivatives == 2 || derivatives == 4 || derivatives == 6) {
         fcn.SetG2Function([&](const std::vector<double> &p) {
            ++calls.g2;
            const double xx = Hxx(X(p.data())), yy = Hyy(Y(p.data()));
            return std::vector<double>{yy, (xx / sx) / sx, xx, (yy / sy) / sy};
         });
      }
      if (derivatives >= 3) {
         fcn.SetHessianFunction([&, derivatives](const std::vector<double> &p, double *h) {
            ++calls.hessian;
            if (derivatives >= 5)
               return false;
            const double xx = Hxx(X(p.data())), yy = Hyy(Y(p.data())), xy = 2. * kRho;
            h[0] = yy;      h[1] = -xy / sx;         h[2] = xy;       h[3] = -yy / sy;
            h[4] = h[1];    h[5] = (xx / sx) / sx;   h[6] = -xx / sx; h[7] = (xy / sx) / sy;
            h[8] = xy;      h[9] = h[6];             h[10] = xx;      h[11] = -xy / sy;
            h[12] = h[3];   h[13] = h[7];            h[14] = h[11];   h[15] = (yy / sy) / sy;
            return true;
         });
      }
      return fcn;
   }
};

void Add(MnUserParameterState &s, const char *name, double scale, double start, int limits)
{
   if (limits == 3) {
      s.Add(name, start * scale, 0.1 * scale, -3. * scale, 3. * scale);
   } else {
      s.Add(name, start * scale, 0.1 * scale);
      if (limits == 1)
         s.SetLowerLimit(name, -3. * scale);
      if (limits == 2)
         s.SetUpperLimit(name, 3. * scale);
   }
}

MnUserParameterState Start(const Model &model, double x, double y, int limits)
{
   MnUserParameterState s;
   s.Add("constant", 0.6);
   Add(s, "x", model.sx, x, limits);
   s.Add("fixed", 0.25, 0.1, 0., 1.);
   s.Fix("fixed");
   Add(s, "y", model.sy, y, limits);
   return s;
}

void PrintDerivatives()
{
   std::cout << "limits,dx,dy,gx,gy,g2x,g2y,hxx,hxy,hyy\n";
   for (int limits = 0; limits <= 3; ++limits) {
      // Use binary-exact internal points and model coefficients where possible.
      const Model model{2., 0.5, 0.25, 0.};
      const auto s = Start(model, 0., 0., limits);
      Calls calls;
      FCNAdapter fcn = model.Objective(4, calls);
      AnalyticalGradientCalculator calc(fcn, s.Trafo());
      MnAlgebraicVector x(std::vector<double>{0.375, -0.625});
      const auto fval = fcn(s.Trafo()(x));
      MinimumParameters p(x, fval);
      const auto gradient = calc(p);
      MnAlgebraicVector g2(2);
      MnAlgebraicSymMatrix h(2);
      if (!calc.G2(p, g2) || !calc.Hessian(p, h))
         std::exit(1);
      std::cout << limits << ',' << x(0) << ',' << x(1) << ',' << gradient.Grad()(0) << ',' << gradient.Grad()(1)
                << ',' << g2(0) << ',' << g2(1) << ',' << h(0, 0) << ',' << h(0, 1) << ',' << h(1, 1) << '\n';
   }
}

void Fit(const Model &model, double x, double y, int limits, unsigned strategy, int derivatives, bool hesse)
{
   Calls calls;
   FCNAdapter fcn = model.Objective(derivatives, calls);
   const auto state = Start(model, x, y, limits);
   auto m = MnMigrad(fcn, state, MnStrategy{strategy})(0, 1.e-4);
   const Calls migrad = calls;
   if (hesse)
      MnHesse{strategy}(fcn, m);

   const double xf = m.UserState().Value("x") / model.sx;
   const double yf = m.UserState().Value("y") / model.sy;
   const double excess = model.Loss(xf - kXTarget, yf - kYTarget);
   double covXX = 0., covXY = 0., covYY = 0.;
   if (m.UserState().HasCovariance()) {
      const auto &c = m.UserState().Covariance();
      covXX = (c(0, 0) / model.sx) / model.sx;
      covXY = (c(0, 1) / model.sx) / model.sy;
      covYY = (c(1, 1) / model.sy) / model.sy;
   }
   std::cout << model.sx << ',' << model.sy << ',' << model.quartic << ',' << model.offset << ',' << x << ',' << y
             << ',' << limits << ',' << strategy << ',' << derivatives << ',' << hesse
             << ',' << m.IsValid() << ',' << m.UserState().CovarianceStatus() << ',' << xf << ',' << yf
             << ',' << excess << ',' << m.Fval() << ',' << m.Edm() << ',' << covXX << ',' << covXY << ',' << covYY
             << ',' << m.NFcn() << ',' << calls.fcn << ',' << calls.grad << ',' << calls.g2 << ',' << calls.hessian
             << ',' << migrad.fcn << ',' << migrad.grad << ',' << migrad.g2 << ',' << migrad.hessian << '\n';
}

} // namespace

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   if (argc == 2 && std::string_view(argv[1]) == "--derivatives") {
      PrintDerivatives();
      return 0;
   }
   std::cout << "sx,sy,quartic,offset,start_x,start_y,limits,strategy,derivatives,hesse,valid,cov_status,x,y,excess,"
                "value,edm,cov_xx,cov_xy,cov_yy,nfcn,fcn,grad,g2,hessian,migrad_fcn,migrad_grad,migrad_g2,migrad_hessian\n";
   for (double s : {1.e-4, 1., 1.e4})
      for (double quartic : {0., 0.25})
         for (double offset : {0., 1000.})
            for (double x : {-2.7, -0.75, 0., 0.7, 2.7})
               for (int limits : {0, 1, 2, 3})
                  for (unsigned strategy : {0, 1, 2})
                     for (int derivatives : {0, 1, 2, 3, 4, 5, 6})
                        for (bool hesse : {false, true})
                           Fit({s, s, quartic, offset}, x, -0.85 * x, limits, strategy, derivatives, hesse);

   // 6e153 keeps the callback's curvature normal, while the two-sided
   // transformation can make the square of its Jacobian overflow.
   for (double s : {1.e150, 3.e153, 6.e153})
      for (double quartic : {0., 0.25})
         for (double x : {-2.7, -0.75, 0., 0.7, 2.7})
            for (unsigned strategy : {0, 1, 2})
               for (int derivatives : {0, 1, 2, 3, 4, 5, 6})
                  for (bool hesse : {false, true})
                     Fit({s, 1., quartic, 0.}, x, -0.85 * x, 3, strategy, derivatives, hesse);
}
