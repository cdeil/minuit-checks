#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnScan.h"
#include "Minuit2/MnSimplex.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>

using namespace ROOT::Minuit2;

struct Quadratic : FCNBase {
   double sign = 1.;
   double up = 1.;
   double offset = 0.;
   bool analytic = false;
   bool gradientFails = false;
   mutable unsigned calls = 0;
   mutable unsigned nonfinite = 0;
   mutable unsigned gradients = 0;

   double Up() const override { return up; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      double result = offset;
      for (unsigned i = 0; i < p.size(); ++i) {
         nonfinite += !std::isfinite(p[i]);
         result += sign * (i + 1) * p[i] * p[i];
      }
      return result;
   }
   bool HasGradient() const override { return analytic; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      ++gradients;
      std::vector<double> result;
      for (unsigned i = 0; i < p.size(); ++i)
         result.push_back(gradientFails ? NAN : 2 * sign * (i + 1) * p[i]);
      return result;
   }
};

MnUserParameterState Start(unsigned n, double value = 0.5)
{
   MnUserParameterState state;
   for (unsigned i = 0; i < n; ++i)
      state.Add(std::to_string(i), value, 0.1);
   return state;
}

void MinosWithoutCovariance()
{
   for (unsigned n : {1u, 2u, 4u}) {
      for (unsigned scenario = 0; scenario < 12; ++scenario) {
         Quadratic f;
         f.up = std::pow(10., (double(scenario % 3) - 1) * 2);
         auto state = Start(n, double(scenario % 5) / 5 + 0.3);
         if (scenario % 4 == 1)
            state.SetLimits(0, -0.5 * std::sqrt(f.up), 2 * std::sqrt(f.up));
         if (scenario % 4 == 2)
            state.SetLowerLimit(0, -0.5 * std::sqrt(f.up));
         if (scenario % 4 == 3)
            state.SetUpperLimit(0, 0.5 * std::sqrt(f.up));
         auto min = MnSimplex(f, state)(0, 1e-8);
         if (!min.IsValid())
            continue;
         const unsigned before = f.calls;
         const MinosError err = MnMinos(f, min).Minos(0);
         const double lower = (min.UserState().Value(0) + err.Lower()) / std::sqrt(f.up);
         const double upper = (min.UserState().Value(0) + err.Upper()) / std::sqrt(f.up);
         std::cout << "minos " << n << ' ' << scenario << ' ' << min.HasCovariance() << ' ' << min.Fval() << ' '
                   << err.LowerValid() << ' ' << err.UpperValid() << ' ' << err.AtLowerLimit() << ' '
                   << err.AtUpperLimit() << ' ' << lower << ' ' << upper << ' ' << err.NFcn() << ' '
                   << f.calls - before << ' ' << f.nonfinite << '\n';
      }
   }
}

double CovarianceError(const MnUserParameterState &state)
{
   if (!state.HasCovariance())
      return std::numeric_limits<double>::quiet_NaN();

   double error = 0.;
   const auto &cov = state.Covariance();
   for (unsigned i = 0; i < cov.Nrow(); ++i)
      for (unsigned j = 0; j <= i; ++j)
         error = std::max(error, std::abs(cov(i, j) * std::sqrt((i + 1.) * (j + 1.)) - (i == j ? 1. : 0.)));
   return error;
}

void Hesse()
{
   for (const unsigned n : {1u, 2u, 3u, 6u, 10u}) {
      for (const unsigned strategy : {0u, 1u, 2u}) {
         for (const unsigned budget : {0u, 1u, 5u, 10u, 24u, 50u, 100u, 200u}) {
            Quadratic f;
            auto min = MnMigrad(f, Start(n), MnStrategy{strategy})(0, 1e-5);
            const auto saved = min.UserState();
            const auto prior = min.NFcn();
            const auto before = f.calls;
            MnHesse{MnStrategy{strategy}}(f, min, budget);
            std::cout << "hesse_min " << n << ' ' << strategy << ' ' << budget << ' ' << prior << ' '
                      << min.NFcn() - prior << ' ' << f.calls - before << ' ' << min.IsValid() << ' '
                      << min.Error().HasReachedCallLimit() << ' ' << min.Error().Dcovar() << ' ' << min.Edm() << ' '
                      << CovarianceError(min.UserState()) << '\n';
            const auto check = [&](const char *tag, const MnUserParameterState &center) {
               const auto next = f.calls;
               const auto state = MnHesse{MnStrategy{strategy}}(f, center, budget);
               std::cout << tag << ' ' << n << ' ' << strategy << ' ' << budget << ' ' << center.NFcn() << ' '
                         << state.NFcn() - center.NFcn() << ' ' << f.calls - next << ' ' << state.IsValid() << ' '
                         << state.CovarianceStatus() << ' ' << state.Edm() << ' ' << CovarianceError(state) << '\n';
            };
            check("hesse_saved", saved);
            check("hesse_user", min.UserState());
         }
      }
   }
}

void Edm()
{
   // An indefinite Hessian can have positive diagonal entries and be invertible.
   struct Saddle : FCNBase {
      double Up() const override { return 1.; }
      double operator()(const std::vector<double> &p) const override
      {
         const double d = p[0] - p[1];
         return p[0] * p[0] + p[1] * p[1] + 4 * p[0] * p[1] + d * d * d * d / 64;
      }
   } f;
   const MnAlgebraicVector x(std::vector<double>{0.25, -0.25});
   const MnAlgebraicVector g(std::vector<double>{-0.4921875, 0.4921875});
   MnAlgebraicSymMatrix v(2);
   v(0, 0) = v(1, 1) = 0.5;
   v(0, 1) = 0.;
   const MinimumState atPoint(MinimumParameters(x, f({0.25, -0.25})), MinimumError(v, 0.),
                             FunctionGradient(g), 0.12, 0);
   const MinimumSeed seed(atPoint, Start(2).Trafo());
   FunctionMinimum prior(seed, {&atPoint, 1}, 1., FunctionMinimum::MnAboveMaxEdm);
#if HAVE_EDM_GOAL
   prior.SetEdmGoal(0.002);
#endif
   MnStrategy strategy{0};
   strategy.SetHessianForcePosDef(0);
   MnHesse{strategy}(f, prior);
   std::cout << "saddle_hesse " << prior.IsValid() << ' ' << prior.IsAboveMaxEdm() << ' ' << prior.Edm() << ' '
             << prior.Error().IsNotPosDef() << ' ' << prior.Error().InvHessian()(0, 0) << '\n';

   const double inf = std::numeric_limits<double>::infinity();
   const double nan = std::numeric_limits<double>::quiet_NaN();
   for (double offset : {-100., 0., 1., 1e7, inf, -inf, nan}) {
      Quadratic fixed;
      fixed.offset = offset;
      auto fixedState = Start(1);
      fixedState.Fix(0);
      MnMigrad migrad(fixed, fixedState);
      const auto min = migrad();
      std::cout << "seed " << offset << ' ' << min.Fval() << ' ' << min.Edm() << ' ' << min.IsValid() << ' '
                << min.IsAboveMaxEdm() << ' ' << min.NFcn() << ' ' << fixed.calls << ' ' << migrad.NumOfCalls() << '\n';
   }

   for (double edm : {-inf, -1., -0., 0., 1., inf, nan}) {
      const MinimumState chosen(atPoint.Parameters(), atPoint.Error(), atPoint.Gradient(), edm, 0);
      const FunctionMinimum min(seed, {&chosen, 1}, 1.);
      std::cout << "status " << edm << ' ' << min.IsValid() << ' ' << min.IsAboveMaxEdm() << '\n';
   }

   for (unsigned n : {1u, 2u, 4u}) {
      for (unsigned strategy : {0u, 1u, 2u}) {
         Quadratic failing;
         failing.analytic = true;
         failing.gradientFails = true;
         MnMigrad migrad(failing, Start(n), MnStrategy{strategy});
         const auto min = migrad();
         std::cout << "nan_calls " << n << ' ' << strategy << ' ' << min.IsValid() << ' ' << min.Edm() << ' '
                   << min.NFcn() << ' ' << migrad.NumOfCalls() << ' ' << failing.calls << '\n';
      }
   }
}

void Goals()
{
   struct Valley : FCNBase {
      double f0 = 0.;
      double bend = 0.;
      double up = 1.;

      double Up() const override { return up; }
      double operator()(const std::vector<double> &p) const override
      {
         const double q = p[1] - bend * p[0] * p[0];
         return f0 + p[0] * p[0] + q * q;
      }
   } f;
   std::mt19937_64 random(0x357D31);
   std::uniform_real_distribution<double> centered(-1, 1);
   for (unsigned id = 0; id < 1500; ++id) {
      f.up = 1.;
      f.bend = std::pow(10., centered(random) * 2);
      f.f0 = id % 7 == 0 ? 0. : std::pow(10., centered(random) * 9);
      const double tolerance = std::pow(10., centered(random) * 4);
      auto start = Start(2);
      start.SetValue(0, centered(random));
      start.SetValue(1, centered(random));
      const unsigned strategy = id % 3;
      auto min = MnMigrad(f, start, MnStrategy{strategy})(0, tolerance);
      const bool oldValid = min.IsValid();
      const bool oldAbove = min.IsAboveMaxEdm();
      const bool budget = min.HasReachedCallLimit();
      const double x = min.UserState().Value(0);
      const double q = min.UserState().Value(1) - f.bend * x * x;
      const double b = -4 * f.bend * x;
      const double a = 2 - 4 * f.bend * q + 8 * f.bend * f.bend * x * x;
      const double g0 = 2 * x - 4 * f.bend * x * q;
      const double g1 = 2 * q;
      const double det = 2 * a - b * b;
      const double trueEdm = (2 * g0 * g0 - 2 * b * g0 * g1 + a * g1 * g1) / (2 * det);
      const double scale = id % 4 == 0 ? 4. : 1.;
#if HAVE_EDM_GOAL
      const double oldGoal = min.EdmGoal();
#else
      const double oldGoal = 0.;
#endif
      min.SetErrorDef(scale);
      f.up = scale;
      MnHesse{MnStrategy{1}}(f, min, 100000);
      std::cout << "goal " << id << ' ' << oldValid << ' ' << oldAbove << ' ' << budget << ' '
                << min.IsValid() << ' ' << min.IsAboveMaxEdm() << ' ' << min.Error().GetStatus()
                << ' ' << min.Edm() << ' ' << tolerance * 0.02 * scale << ' ' << trueEdm << ' '
                << det << ' ' << x * x + q * q << ' ' << f.f0 << ' ' << oldGoal
#if HAVE_EDM_GOAL
                << ' ' << min.EdmGoal()
#else
                << ' ' << 0.
#endif
                << '\n';
   }
}

void FixedAndScan()
{
   for (unsigned n : {1u, 2u, 4u}) {
      for (unsigned mode = 0; mode < 6; ++mode) {
         Quadratic f;
         auto state = Start(n, 0.25);
         const bool lower = mode % 2;
         if (mode >= 4)
            state.Fix(0);
         if (lower)
            state.SetLowerLimit(0, mode >= 4 ? 0.5 : 0.);
         else
            state.SetUpperLimit(0, mode >= 4 ? -0.5 : 0.);
         if (mode < 2)
            state.Fix(0);
         if (mode < 4)
            state.SetValue(0, lower ? -0.75 : 0.75);
         if (mode >= 2 && mode < 4)
            state.Fix(0);
         const auto min = MnMigrad(f, state)();
         unsigned prior = f.calls;
         const double independent = f(min.UserState().Params());
         std::cout << "fixed " << n << ' ' << mode << ' ' << min.IsValid() << ' ' << min.UserState().Value(0) << ' '
                   << min.Fval() << ' ' << independent << ' ' << prior << '\n';
      }
   }

   Quadratic f;
   auto start = Start(2);
   start.SetLimits(0, -1, 1);
   MnScan scan(f, start);
   unsigned step = 0;
   for (const auto levels : {0u, 1u, 2u, 6u, 41u}) {
      for (const auto [lo, hi] : {std::pair{0., 0.}, std::pair{-2., 2.}, std::pair{2., -2.}}) {
         const auto before = f.calls;
         const auto reported = scan.NumOfCalls();
         const auto points = scan.Scan(0, levels, lo, hi);
         std::cout << "scan " << step++ << ' ' << points.size() << ' ' << f.calls - before << ' '
                   << scan.NumOfCalls() - reported << ' ' << f.calls << ' ' << scan.NumOfCalls() << ' '
                   << scan.State().Value(0) << '\n';
      }
   }
}

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   MinosWithoutCovariance();
   Hesse();
   Edm();
   Goals();
   FixedAndScan();
}
