#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPosDef.h"
#include "Minuit2/MnPrint.h"

#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>

using namespace ROOT::Minuit2;

struct Bowl : FCNBase {
   double unit = 1.;
   double center = 0.;
   double strength = 1.;
   double offset = 0.;
   bool analytic = false;
   mutable unsigned calls = 0;

   double Up() const override { return strength; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const double z = p[0] / unit - center;
      return offset + strength * z * z;
   }
   bool HasGradient() const override { return analytic; }
   bool HasHessian() const override { return analytic; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      return {2 * strength * (p[0] / unit - center) / unit};
   }
   std::vector<double> Hessian(const std::vector<double> &) const override
   {
      return {2 * strength / (unit * unit)};
   }
};

void Quadratics()
{
   std::mt19937_64 random(0x82EA56);
   std::uniform_real_distribution<double> centered(-1, 1);
   std::cout << "case id bound unit analytic strategy valid status xerror error edm objcalls nfcn\n";
   for (int id = 0; id < 6000; ++id) {
      Bowl f;
      f.unit = std::pow(10., centered(random) * 20);
      f.center = centered(random);
      f.strength = std::pow(10., centered(random) * 6);
      f.offset = f.strength * (id % 7 == 0 ? 0. : std::pow(10., centered(random) * 6));
      f.analytic = id % 2;
      const int bound = (id / 2) % 4;
      const unsigned strategy = (id / 8) % 3;
      MnUserParameterState state;
      state.Add("x", f.unit * (f.center + centered(random) * 4), f.unit * (0.05 + std::abs(centered(random))));
      if (bound == 1)
         state.SetLowerLimit(0, f.unit * (f.center - 2));
      if (bound == 2)
         state.SetUpperLimit(0, f.unit * (f.center + 4));
      if (bound == 3)
         state.SetLimits(0, f.unit * (f.center - 2), f.unit * (f.center + 4));
      const auto min = MnMigrad(f, state, MnStrategy{strategy})(0, 0.01);
      const auto &fit = min.UserState();
      auto line = [&](const char *name, const MnUserParameterState &s, bool valid, unsigned calls) {
         std::cout << name << ' ' << id << ' ' << bound << ' ' << f.unit << ' ' << f.analytic << ' ' << strategy
                   << ' ' << valid << ' ' << s.CovarianceStatus() << ' ' << s.Value(0) / f.unit - f.center
                   << ' ' << (s.HasCovariance() ? std::sqrt(s.Covariance()(0, 0)) / f.unit : NAN)
                   << ' ' << s.Edm() / f.strength << ' ' << calls << ' ' << s.NFcn() << '\n';
      };
      line("fit", fit, min.IsValid(), f.calls);
      const unsigned before = f.calls;
      state.SetValue(0, f.unit * f.center);
      const auto hes = MnHesse{MnStrategy{strategy}}(f, state);
      line("hesse", hes, hes.IsValid(), f.calls - before);
   }
}

void Matrices()
{
   const MnMachinePrecision prec;
   unsigned id = 0;
   for (const double a : {-1e9, -1e15, -1e16, -1e20, -1e150, -1e300, -1e308}) {
      for (const double b : {0., 1., 1e16, 1e160, 1e308}) {
         for (const double c : {0., 1., 1e10, 1e160, 1e308}) {
            for (const bool flip : {false, true}) {
               MnAlgebraicSymMatrix m(2);
               m(flip, flip) = a;
               m(1 - flip, 1 - flip) = b;
               m(0, 1) = c;
               const auto result = MnPosDef()(MinimumError(m, 0.), prec);
               const auto &h = result.InvHessian();
               const bool finite = std::isfinite(h(0, 0)) && std::isfinite(h(1, 1)) && std::isfinite(h(0, 1));
               const bool pd = finite && h(0, 0) > 0 && h(1, 1) > 0 &&
                               std::abs(h(0, 1)) / std::sqrt(h(0, 0)) / std::sqrt(h(1, 1)) < 1;
               std::cout << "matrix " << id++ << ' ' << a << ' ' << b << ' ' << c << ' ' << flip << ' '
                         << finite << ' ' << pd << ' ' << result.IsAccurate() << ' ' << h(0, 0) << ' '
                         << h(1, 1) << ' ' << h(0, 1) << '\n';
            }
         }
      }
   }
}

void SaddleHesse()
{
   struct Saddle : FCNBase {
      double curvature = 1.;
      double Up() const override { return 1.; }
      double operator()(const std::vector<double> &p) const override
      {
         const double xx = p[0] * p[0];
         return curvature * (xx * xx - xx) + p[1] * p[1];
      }
      bool HasGradient() const override { return true; }
      bool HasHessian() const override { return true; }
      std::vector<double> Gradient(const std::vector<double> &p) const override
      {
         return {curvature * p[0] * (4 * p[0] * p[0] - 2), 2 * p[1]};
      }
      std::vector<double> Hessian(const std::vector<double> &p) const override
      {
         return {curvature * (12 * p[0] * p[0] - 2), 0., 0., 2.};
      }
   } f;
   MnUserParameterState state;
   state.Add("x", 0., 0.1);
   state.Add("y", 0., 0.1);
   for (double curvature : {1e9, 1e15, 1e16, 1e20, 1e100}) {
      f.curvature = curvature;
      const auto result = MnHesse{}(f, state);
      std::cout << "saddle_covariance " << curvature << ' ' << result.CovarianceStatus() << ' '
                << result.HasCovariance() << ' ' << result.Edm() << ' '
                << result.Error(0) << ' ' << result.Error(1) << '\n';
   }
}

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   Quadratics();
   Matrices();
   SaddleHesse();
}
