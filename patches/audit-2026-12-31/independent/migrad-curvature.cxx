#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;

struct Wells : FCNBase {
   double unitX = 1.;
   double unitY = 1.;
   double bend = 0.;
   double height = 1.;
   double weight = 1.;
   double offset = 0.;
   int derivatives = 0;
   mutable unsigned calls = 0;

   double Up() const override { return 1.; }
   double Excess(const std::vector<double> &p) const
   {
      const double u = p[0] / unitX;
      const double v = p[1] / unitY - bend * u;
      return height * (u * u - 1) * (u * u - 1) + weight * v * v;
   }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return offset + Excess(p);
   }
   bool HasGradient() const override { return derivatives >= 1; }
   bool HasHessian() const override { return derivatives >= 2; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const double u = p[0] / unitX;
      const double v = p[1] / unitY - bend * u;
      return {(4 * height * u * (u * u - 1) - 2 * weight * bend * v) / unitX, 2 * weight * v / unitY};
   }
   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      const double u = p[0] / unitX;
      const double xx = (4 * height * (3 * u * u - 1) + 2 * weight * bend * bend) / (unitX * unitX);
      const double xy = -2 * weight * bend / (unitX * unitY);
      const double yy = 2 * weight / (unitY * unitY);
      return {xx, xy, xy, yy};
   }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::mt19937_64 random(0xB29D1);
   std::uniform_real_distribution<double> centered(-1, 1);
   std::cout << std::setprecision(17);
   std::cout << "id strategy derivatives bound unitX unitY offset x0 y0 valid above limit actual reported excess"
                " x y edm covstatus dcovar repaired_states max_v_error\n";
   for (unsigned id = 0; id < 18000; ++id) {
      Wells f;
      f.derivatives = id % 3;
      const unsigned strategy = (id / 3) % 3;
      const bool bound = (id / 9) % 2;
      const double scale = id % 5 == 0 ? 8. : 3.;
      f.unitX = std::pow(10., centered(random) * scale);
      f.unitY = std::pow(10., centered(random) * scale);
      f.bend = centered(random) * 2;
      f.height = std::pow(10., centered(random) * 3);
      f.weight = std::pow(10., centered(random) * 3);
      f.offset = id % 7 == 0 ? 0. : std::pow(10., centered(random) * 10);
      const double x0 = id % 11 == 0 ? 0. : centered(random) * 0.25;
      const double y0 = centered(random) * 2;
      MnUserParameterState state;
      state.Add("x", x0 * f.unitX, 0.1 * f.unitX);
      state.Add("y", y0 * f.unitY, 0.1 * f.unitY);
      if (bound) {
         state.SetLimits(0, -3 * f.unitX, 3 * f.unitX);
         state.SetLimits(1, -6 * f.unitY, 6 * f.unitY);
      }
      const auto min = MnMigrad(f, state, MnStrategy{strategy})(0, 0.01);
      const auto &s = min.UserState();
      double covarianceError = NAN;
      if (s.HasCovariance()) {
         const auto &cov = s.Covariance();
         const double xx = 1 / (4 * f.height);
         const double xy = f.bend * xx;
         const double yy = 1 / f.weight + f.bend * f.bend * xx;
         covarianceError = std::max({std::abs(cov(0, 0) / (f.unitX * f.unitX * xx) - 1),
                                     std::abs(cov(1, 1) / (f.unitY * f.unitY * yy) - 1),
                                     std::abs(cov(0, 1) / (f.unitX * f.unitY) - xy) / std::sqrt(xx * yy)});
      }
      const auto repaired = std::count_if(min.States().begin(), min.States().end(),
                                          [](const MinimumState &s) { return s.Error().IsMadePosDef(); });
      std::cout << id << ' ' << strategy << ' ' << f.derivatives << ' ' << bound << ' ' << f.unitX << ' ' << f.unitY
                << ' ' << f.offset << ' ' << x0 << ' ' << y0 << ' ' << min.IsValid() << ' ' << min.IsAboveMaxEdm()
                << ' ' << min.HasReachedCallLimit() << ' ' << f.calls << ' ' << min.NFcn() << ' '
                << f.Excess(s.Params()) << ' ' << s.Value(0) / f.unitX << ' ' << s.Value(1) / f.unitY << ' '
                << min.Edm() << ' ' << s.CovarianceStatus() << ' ' << min.Error().Dcovar() << ' '
                << repaired << ' ' << covarianceError << '\n';
   }
}
