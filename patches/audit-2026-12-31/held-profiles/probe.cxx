#include "Math/Functor.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

namespace {
constexpr double Inf = std::numeric_limits<double>::infinity();

double Loss(double x)
{
   const double square = x * x;
   return square * (1. + square / 8.);
}

struct Objective : FCNBase {
   double operator()(const std::vector<double> &p) const override
   {
      calls.push_back(p[0]);
      return Loss(p[0]);
   }
   double Up() const override { return 1.; }
   bool HasGradient() const override { return true; }
   bool HasHessian() const override { return true; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const double x = p[0];
      return {x * (2. + x * x / 2.)};
   }
   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      const double x = p[0];
      return {2. + 1.5 * x * x};
   }
   mutable std::vector<double> calls;
};

void Native(double lo, double hi)
{
   Objective fcn;
   MnUserParameterState state;
   state.Add("x", 0., 0.1);
   if (std::isfinite(lo) && std::isfinite(hi))
      state.SetLimits(0, lo, hi);
   else if (std::isfinite(lo))
      state.SetLowerLimit(0, lo);
   else if (std::isfinite(hi))
      state.SetUpperLimit(0, hi);
   const auto fit = MnMigrad(fcn, state)(0, 0.01);
   if (!fit.IsValid()) {
      std::cerr << "invalid fit\n";
      std::exit(1);
   }
   fcn.calls.clear();
   const MnMinos minos(fcn, fit);
   const auto lower = minos.Loval(0);
   const auto upper = minos.Upval(0);
   const double center = fit.UserState().Value(0);
   const MinosError err(0, center, lower, upper);
   std::cout << "native " << lo << ' ' << hi << " fit " << center << ' ' << fit.Fval()
             << " error " << fit.UserState().Error(0) << '\n';
   const std::pair<const MnCross *, double> sides[] = {{&lower, err.Lower()}, {&upper, err.Upper()}};
   std::size_t offset = 0;
   for (auto [side, error] : sides) {
      auto endpoint = center + error;
      std::cout << side->IsValid() << ' ' << side->AtLimit() << " endpoint " << endpoint << " rise " << Loss(endpoint) - fit.Fval()
                << " state " << side->State().Value(0) << ' ' << side->State().Fval()
                << " calls " << side->NFcn();
      for (std::size_t i = offset; i < offset + side->NFcn() && i < fcn.calls.size(); ++i)
         std::cout << ' ' << fcn.calls[i];
      std::cout << '\n';
      offset += side->NFcn();
   }
   if (offset != fcn.calls.size())
      std::cout << "actual total " << fcn.calls.size() << '\n';
}

void Wrapper(double lo, double hi)
{
   std::vector<double> calls;
   ROOT::Math::Functor fcn([&](const double *p) {
      calls.push_back(p[0]);
      return Loss(p[0]);
   }, 1);
   Minuit2Minimizer min;
   min.SetFunction(fcn);
   min.SetPrintLevel(-1);
   min.SetTolerance(0.01);
   if (std::isfinite(lo) && std::isfinite(hi))
      min.SetLimitedVariable(0, "x", 0., 0.1, lo, hi);
   else if (std::isfinite(lo))
      min.SetLowerLimitedVariable(0, "x", 0., 0.1, lo);
   else if (std::isfinite(hi))
      min.SetUpperLimitedVariable(0, "x", 0., 0.1, hi);
   else
      min.SetVariable(0, "x", 0., 0.1);
   if (!min.Minimize()) {
      std::cerr << "invalid wrapper fit\n";
      std::exit(1);
   }
   calls.clear();
   double lower = NAN, upper = NAN;
   const int oldstatus = min.Status();
   const bool valid = min.GetMinosError(0, lower, upper);
   std::cout << "wrapper " << lo << ' ' << hi << " fit " << min.X()[0] << ' ' << min.MinValue()
             << " error " << min.Errors()[0] << " valid/status " << valid << ' ' << min.MinosStatus()
             << ' ' << min.Status() - oldstatus << " endpoints " << min.X()[0] + lower << ' ' << min.X()[0] + upper
             << " rises " << Loss(min.X()[0] + lower) - min.MinValue() << ' ' << Loss(min.X()[0] + upper) - min.MinValue()
             << " calls " << calls.size();
   for (double x : calls)
      std::cout << ' ' << x;
   std::cout << '\n';
}
}

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   constexpr double wide = 0.95;
   constexpr double narrow = 0.945;
   constexpr double farther = 0.96;
   for (double limit : {wide, narrow, farther, 0.94}) {
      std::cout << "bound " << limit << " level " << Loss(limit) << '\n';
      for (auto [lower, upper] : {std::pair{-Inf, limit}, std::pair{-limit, Inf}, std::pair{-3., limit}, std::pair{-limit, 3.}, std::pair{-limit, limit}}) {
         Native(lower, upper);
         Wrapper(lower, upper);
      }
   }
   std::cout << "true endpoint " << std::sqrt(std::sqrt(24.) - 4.) << '\n';
   Native(-Inf, Inf);
   Wrapper(-Inf, Inf);
}
