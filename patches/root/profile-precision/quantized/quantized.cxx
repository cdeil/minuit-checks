#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cassert>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <optional>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

namespace {
constexpr double Up = 0.30;
constexpr double Bin = 0x1p-10;
const double Scale = std::sqrt(Bin / 2.);
constexpr double Transition = 0.01;
static_assert(std::numeric_limits<float>::is_iec559 && std::numeric_limits<float>::digits == 24);

double SmoothHinge(double x)
{
   if (x <= 0.)
      return 0.;
   if (x >= Transition)
      return x - Transition / 2.;
   const double t = x / Transition;
   return Transition * t * t * t * (1. - t / 2.);
}

std::array<double, 2> HiddenDerivatives(double z, double slope)
{
   const double d = 0.94 + slope * z - 0.999 * z * z;
   const double dp = slope - 1.998 * z;
   const double t = std::clamp(d / Transition, 0., 1.);
   const double w = t * t * (3. - 2. * t);
   const double wp = 6. * t * (1. - t) / Transition;
   return {2. * z + w * dp, 2. - 1.998 * w + wp * dp * dp};
}

enum class Shape { Quadratic, Skew, Logit, Left, Right };

struct Cost final : FCNBase {
   Cost(Shape shape, double offset, double center, double strength, int observations, int successes, bool quantized)
      : shape(shape), offset(offset), center(center), strength(strength), observations(observations),
        successes(successes), quantized(quantized)
   {}

   double Up() const override { return ::Up; }

   double Rise(double x) const
   {
      if (shape == Shape::Left || shape == Shape::Right) {
         const double local = x - center;
         if (std::abs(local) >= Scale)
            return local * local;
         const double z = local / Scale;
         const double slope = shape == Shape::Left ? 0.02 : -0.02;
         const double square = z * z;
         return (Bin / 2.) * (square + SmoothHinge(0.94 + slope * z + 0.001 * square - square));
      }
      if (shape == Shape::Logit) {
         const double logOnePlusExp = std::max(x, 0.) + std::log1p(std::exp(-std::abs(x)));
         return observations * logOnePlusExp - successes * x;
      }
      const double z = (x - center) / std::sqrt(::Up);
      const double square = z * z;
      if (shape == Shape::Skew)
         return ::Up * (square + strength * z * square / (1. + square));
      return strength * ::Up * square;
   }

   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      const double value = offset + Rise(x[0]);
      // Keep the conversion explicit even with excess floating-point evaluation precision.
      volatile float rounded = static_cast<float>(value);
      return quantized ? double(rounded) : value;
   }

   bool HasGradient() const override { return derivatives; }
   bool HasG2() const override { return derivatives; }
   bool HasHessian() const override { return derivatives; }

   std::vector<double> Gradient(const std::vector<double> &x) const override
   {
      ++gradientCalls;
      const double local = x[0] - center;
      if (std::abs(local) >= Scale)
         return {2. * local};
      const double slope = shape == Shape::Left ? 0.02 : -0.02;
      return {Scale * HiddenDerivatives(local / Scale, slope)[0]};
   }

   std::vector<double> G2(const std::vector<double> &x) const override
   {
      ++hessianCalls;
      const double local = x[0] - center;
      if (std::abs(local) >= Scale)
         return {2.};
      const double slope = shape == Shape::Left ? 0.02 : -0.02;
      return {HiddenDerivatives(local / Scale, slope)[1]};
   }

   std::vector<double> Hessian(const std::vector<double> &x) const override { return G2(x); }

   double CovarianceAt(double x) const
   {
      if (shape == Shape::Left || shape == Shape::Right) {
         const double local = x - center;
         if (std::abs(local) >= Scale)
            return ::Up;
         const double slope = shape == Shape::Left ? 0.02 : -0.02;
         return 2. * ::Up / HiddenDerivatives(local / Scale, slope)[1];
      }
      if (shape == Shape::Quadratic)
         return ::Up / strength;
      if (shape == Shape::Logit)
         return 2. * ::Up * (2. + 2. * std::cosh(x)) / observations;
      const double z = (x - center) / std::sqrt(::Up);
      const double square = z * z;
      const double den = 1. + square;
      return 2. * ::Up / (2. + strength * 2. * z * (3. - square) / (den * den * den));
   }

   std::array<double, 4> Exact() const
   {
      double minimum = center;
      if (shape == Shape::Logit)
         minimum = std::log(double(successes) / (observations - successes));
      if (shape == Shape::Left || shape == Shape::Right) {
         const double slope = shape == Shape::Left ? 0.02 : -0.02;
         double a = -1., b = 1.;
         for (int i = 0; i < 64; ++i) {
            const double mid = (a + b) / 2.;
            if (HiddenDerivatives(mid, slope)[0] < 0.)
               a = mid;
            else
               b = mid;
         }
         const double z = (a + b) / 2.;
         minimum = center + Scale * z;
         const double endpoint = std::sqrt(::Up + Rise(minimum));
         assert(endpoint > Scale);
         return {minimum, center - endpoint - minimum, center + endpoint - minimum, CovarianceAt(minimum)};
      }
      const auto crossing = [&](double sign) {
         double inner = minimum, outer = minimum + 6. * sign;
         for (int i = 0; i < 64; ++i) {
            const double mid = (inner + outer) / 2.;
            if (Rise(mid) - Rise(minimum) < ::Up)
               inner = mid;
            else
               outer = mid;
         }
         return (inner + outer) / 2. - minimum;
      };
      return {minimum, crossing(-1.), crossing(1.), CovarianceAt(minimum)};
   }

   Shape shape;
   double offset, center, strength;
   int observations, successes;
   bool quantized;
   bool derivatives = false;
   mutable unsigned calls = 0, gradientCalls = 0, hessianCalls = 0;
};

struct Plateau {
   double lower, upper, midpoint;
};

// For a round-once quadratic, the two edges of the lowest observed bin have
// the same objective before rounding. Their midpoint is the true minimum.
// For any unimodal objective, the outer probes bound the minimum.
std::optional<Plateau> FindPlateau(const Cost &cost, const FunctionMinimum &fit)
{
   const auto &state = fit.UserState();
   const double eps = state.Precision().Eps(), x = state.Value(0), y = fit.Fval();
   const double radius = state.Error(0) / 8.;
   if (eps < 1.e-8 || eps > 1.e-4 || cost.HasGradient() || !fit.IsValid() || state.CovarianceStatus() != 3 ||
       !std::isfinite(radius) || radius <= 0. || !std::isfinite(y) ||
       eps * std::abs(y) > 0.003 * cost.Up() || static_cast<float>(y) != y)
      return {};

   const auto edge = [&](double outer) -> std::optional<std::array<double, 2>> {
      double inner = x;
      if (!(cost({outer}) > y))
         return {};
      for (int i = 0; i < 8; ++i) {
         const double mid = (inner + outer) / 2.;
         const double value = cost({mid});
         if (value == y)
            inner = mid;
         else if (value > y)
            outer = mid;
         else
            return {};
      }
      return std::array<double, 2>{inner, outer};
   };
   const auto left = edge(x - radius), right = edge(x + radius);
   if (!left || !right)
      return {};
   const double midpoint = ((*left)[0] + (*left)[1] + (*right)[0] + (*right)[1]) / 4.;
   return Plateau{(*left)[1], (*right)[1], midpoint};
}

void Run(const std::string &name, int seed, Cost &cost, double start, double error, bool paired, double tolerance = 0.1)
{
   cost.calls = cost.gradientCalls = cost.hessianCalls = 0;
   MnUserParameterState state;
   state.Add("x", start, error);
   if (cost.quantized)
      state.SetPrecision(1.e-7);
   auto fit = MnMigrad(cost, state, MnStrategy{1})(0, tolerance);
   const unsigned initialCalls = cost.calls;
   unsigned restartReported = 0;
   unsigned probeCalls = 0;
   bool accepted = false;
   const double initialX = fit.UserState().Value(0);
   double proposal = initialX;
   std::optional<Plateau> plateau;
   if (paired) {
      plateau = FindPlateau(cost, fit);
      if (plateau && std::abs(plateau->midpoint - initialX) > fit.UserState().Error(0) / 2048. &&
          cost({plateau->midpoint}) == fit.Fval()) {
         probeCalls = cost.calls - initialCalls;
         proposal = plateau->midpoint;
         state = fit.UserState();
         state.SetValue(0, proposal);
         auto restart = MnMigrad(cost, state, MnStrategy{1})(50);
         restartReported = restart.NFcn();
         const double oldDistance = std::abs(fit.UserState().Value(0) - proposal);
         const double newDistance = std::abs(restart.UserState().Value(0) - proposal);
         if (restart.IsValid() && restart.UserState().CovarianceStatus() == 3 && restart.Fval() <= fit.Fval() &&
             newDistance < oldDistance / 2.) {
            fit = restart;
            accepted = true;
         }
      } else {
         probeCalls = cost.calls - initialCalls;
      }
   }
   const unsigned parentCalls = cost.calls;
   const auto exact = cost.Exact();
   const double nan = std::numeric_limits<double>::quiet_NaN();
   bool lower = false, upper = false;
   double dxLower = nan, dxUpper = nan;
   unsigned profileReported = 0;
   if (fit.IsValid()) {
      const auto profile = MnMinos(cost, fit, 1).Minos(0);
      lower = profile.LowerValid();
      upper = profile.UpperValid();
      dxLower = profile.Lower();
      dxUpper = profile.Upper();
      profileReported = profile.NFcn();
   }
   const double x = fit.UserState().Value(0);
   const double covariance = fit.UserState().HasCovariance() ? fit.UserState().Covariance()(0, 0) : nan;
   std::cout << name << ',' << seed << ',' << cost.quantized << ',' << paired << ',' << fit.IsValid() << ','
             << fit.UserState().CovarianceStatus() << ',' << x << ',' << covariance << ',' << fit.Fval() << ','
             << lower << ',' << upper << ',' << dxLower << ',' << dxUpper << ',' << exact[0] << ',' << exact[1]
             << ',' << exact[2] << ',' << exact[3] << ',' << initialCalls << ',' << probeCalls << ',' << parentCalls
             << ',' << cost.calls << ',' << restartReported << ',' << profileReported << ',' << accepted << ','
             << proposal << ',' << std::abs((cost.Rise(x + dxLower) - cost.Rise(exact[0])) / cost.Up() - 1.) << ','
             << std::abs((cost.Rise(x + dxUpper) - cost.Rise(exact[0])) / cost.Up() - 1.) << ','
             << (plateau ? plateau->lower : nan) << ',' << (plateau ? plateau->upper : nan) << ','
             << cost.gradientCalls << ',' << cost.hessianCalls << ',' << cost.CovarianceAt(x) << '\n';
}
}

int main()
{
   MnPrint::SetGlobalLevel(-1);
   Cost left(Shape::Left, 8192.5, 0., 0., 0, 0, true);
   Cost right(Shape::Right, 8192.5, 0., 0., 0, 0, true);
   for (int i = -50000; i <= 50000; ++i) {
      const double x = i * Scale / 20000.;
      assert(left({x}) == right({x}));
   }
   std::cout << std::setprecision(17);
   std::cout << "case,seed,float,paired,valid,cov_status,x,cov,fval,lower,upper,lower_dx,upper_dx,"
                "true_x,true_lower_dx,true_upper_dx,true_cov,initial_calls,probe_calls,parent_calls,calls,"
                "restart_reported,profile_reported,accepted,proposal,lower_level_error,upper_level_error,"
                "plateau_lower,plateau_upper,gradient_calls,hessian_calls,local_cov\n";
   for (bool quantized : {false, true}) {
      for (bool paired : {false, true}) {
         for (const auto shape : {Shape::Left, Shape::Right}) {
            Cost cost(shape, 8192.5, 0., 0., 0, 0, quantized);
            Run(shape == Shape::Left ? "blind-left" : "blind-right", 0, cost, 0.4, 0.2, paired);
         }
         Cost centered(Shape::Right, 0., 0., 0., 0, 0, quantized);
         Run("centered", 0, centered, 0.4, 0.2, paired);
         Run("centered-tight", 0, centered, 0.4, 0.2, paired, 1.e-6);
         centered.derivatives = true;
         Run("centered-analytic", 0, centered, 0.4, 0.2, paired, 1.e-6);
         for (int seed = 0; seed < 144; ++seed) {
            const double phase = (seed % 12) * Bin / 12.;
            const double center = ((seed % 7) - 3) * .037;
            const double start = center + ((seed % 31) - 15) * 0.071;
            const double curvature = std::pow(2., (seed / 12) % 4);
            const double skew = 0.8 * (seed % 2 == 0 ? 1. : -1.);
            Cost quadratic(Shape::Quadratic, 8192.5 + phase, center, curvature, 0, 0, quantized);
            Cost asymmetric(Shape::Skew, 8192.5 + phase, center, skew, 0, 0, quantized);
            Cost blind(Shape::Right, 8192.5, center, 0., 0, 0, quantized);
            Run("blind-panel", seed, blind, start, 0.2, paired);
            Run("quadratic", seed, quadratic, start, 0.2, paired);
            Run("skew", seed, asymmetric, start, 0.2, paired);
            const int n = 2 + seed % 16;
            const int k = 1 + (seed / 16) % (n - 1);
            Cost logit(Shape::Logit, 8192.5 + phase, 0., 0., n, k, quantized);
            Run("logit", seed, logit, start, 0.2, paired);
         }
      }
   }
}
