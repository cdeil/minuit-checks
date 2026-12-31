#include "Math/Functor.h"
#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Loss final : FCNBase {
   unsigned model = 1;
   double offset = 16.;
   double scale = 1.;
   double correlation = 0.;
   double up = 1.;
   unsigned rounding = 1;
   mutable unsigned calls = 0;
   mutable unsigned bad = 0;
   mutable double best = std::numeric_limits<double>::infinity();

   double Cost(double x, double y, double z = 0.) const
   {
      const double y2 = y * y;
      const double e = x - correlation * (model == 4 ? y2 : y);
      double val = offset + scale * e * e + y2 + z * z;
      if (model == 1 || model == 3 || model == 4)
         val += y2 * y2 * (-5. + 3. * y2);
      if (model == 2)
         val += y2 * (y2 + .1 * e * e);
      if (model == 3)
         val += z * .2 * y;
      if (rounding == 1)
         return static_cast<float>(val);
      if (rounding == 2)
         return std::ldexp(std::nearbyint(std::ldexp(val, 16)), -16);
      return val;
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      if (std::any_of(p.begin(), p.end(), [](double v) { return !std::isfinite(v); }))
         ++bad;
      const double val = Cost(p[0], p[1], p.size() > 2 ? p[2] : 0.);
      if (val < best)
         best = val;
      return val;
   }

   double Up() const override { return up; }

   void Reset() const
   {
      calls = 0;
      bad = 0;
      best = std::numeric_limits<double>::infinity();
   }
};

void PrintState(const MnUserParameterState &s)
{
   std::cout << ' ' << s.IsValid() << ' ' << s.Fval() << ' ' << s.Edm() << ' ' << s.NFcn() << ' '
             << s.CovarianceStatus();
   for (unsigned i = 0; i < s.Params().size(); ++i)
      std::cout << ' ' << s.Value(i) << ' ' << s.Error(i);
}

void PrintCross(const MnCross &cross)
{
   std::cout << ' ' << cross.IsValid() << ' ' << cross.AtLimit() << ' ' << cross.AtMaxFcn() << ' '
             << cross.NewMinimum() << ' ' << cross.Value() << ' ' << cross.NFcn();
   PrintState(cross.State());
}

void RunWrapper(Loss &loss, double x, double step, unsigned limits, double precision, unsigned strat, unsigned budget)
{
   Minuit2Minimizer wrapper(kMigrad);
   ROOT::Math::Functor functor([&](const double *p) { return loss(std::vector<double>{p[0], p[1]}); }, 2);
   wrapper.SetFunction(functor);
   if (limits == 1)
      wrapper.SetLimitedVariable(0, "x", x, step, -.25, .25);
   else if (limits == 2)
      wrapper.SetLowerLimitedVariable(0, "x", x, step, 0.);
   else if (limits == 3)
      wrapper.SetUpperLimitedVariable(0, "x", x, step, 0.);
   else
      wrapper.SetVariable(0, "x", x, step);
   wrapper.SetVariable(1, "y", 0., .5);
   wrapper.SetStrategy(strat);
   wrapper.SetMaxFunctionCalls(budget);
   if (precision)
      wrapper.SetPrecision(precision);
   wrapper.SetTolerance(.1);
   wrapper.SetPrintLevel(-1);
   wrapper.SetErrorDef(loss.up);
   const bool fit = wrapper.Minimize();
   std::cout << "wrapper-fit " << fit << ' ' << wrapper.MinValue() << ' ' << wrapper.Edm() << ' '
             << wrapper.X()[0] << ' ' << wrapper.X()[1] << ' ' << wrapper.Errors()[0] << ' '
             << wrapper.Errors()[1] << ' ' << loss.calls << ' ' << loss.bad << '\n';
   if (!fit)
      return;
   loss.Reset();
   double lower = 0.;
   double upper = 0.;
   const bool profile = wrapper.GetMinosError(1, lower, upper);
   std::cout << "wrapper-minos " << profile << ' ' << wrapper.Status() << ' ' << wrapper.MinValue() << ' '
             << wrapper.Edm() << ' ' << wrapper.X()[0] << ' ' << wrapper.X()[1] << ' ' << wrapper.Errors()[0] << ' '
             << wrapper.Errors()[1] << ' ' << lower << ' ' << upper << ' ' << loss.calls << ' ' << loss.bad << ' '
             << loss.best << '\n';
}

void Run(unsigned id, Loss &loss, double x, double step, unsigned limits, double precision, unsigned strat,
         unsigned budget, bool contour = false)
{
   MnUserParameterState input;
   if (limits == 1)
      input.Add("x", x, step, -.25, .25);
   else {
      input.Add("x", x, step);
      if (limits == 2)
         input.SetLowerLimit(0, 0.);
      if (limits == 3)
         input.SetUpperLimit(0, 0.);
   }
   input.Add("y", 0., .5);
   if (contour)
      input.Add("z", .002, .02);
   if (precision)
      input.SetPrecision(precision);
   const auto fit = MnMigrad(loss, input, MnStrategy(strat))(budget, .1);
   std::cout << "fit " << id << ' ' << fit.IsValid() << ' ' << loss.calls << ' ' << loss.bad;
   PrintState(fit.UserState());
   std::cout << '\n';
   if (!fit.IsValid() || loss.bad)
      return;
   auto minos = MnMinos(loss, fit, strat);
   loss.Reset();
   const MnCross lower = minos.Loval(1, budget, .1);
   std::cout << "lower " << id << ' ' << loss.calls << ' ' << loss.bad << ' ' << loss.best;
   PrintCross(lower);
   std::cout << '\n';
   loss.Reset();
   const MnCross upper = minos.Upval(1, budget, .1);
   std::cout << "upper " << id << ' ' << loss.calls << ' ' << loss.bad << ' ' << loss.best;
   PrintCross(upper);
   std::cout << '\n';
   if (contour) {
      loss.Reset();
      auto result = MnContours(loss, fit, strat).Contour(1, 2, 10);
      std::cout << "contour " << id << ' ' << loss.calls << ' ' << loss.bad << ' ' << loss.best << ' '
                << result.NFcn() << ' ' << result().size();
      for (const auto &point : result())
         std::cout << ' ' << point.first << ' ' << point.second;
      std::cout << '\n';
   }
}

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   if (argc > 1 && std::string(argv[1]) == "shifts") {
      for (unsigned rounding : {0u, 1u}) {
         for (double offset : {4., 16., 64.}) {
            for (double scale : {.25, 1., 4.}) {
               for (double start : {-.00323, .00323}) {
                  for (int i = -60; i <= 60; ++i) {
                     Loss loss;
                     loss.correlation = i / 40.;
                     loss.model = 4;
                     loss.rounding = rounding;
                     loss.offset = offset;
                     loss.scale = scale;
                     std::cout << "case " << rounding << ' ' << offset << ' ' << scale << ' ' << start << ' '
                               << loss.correlation << '\n';
                     RunWrapper(loss, start, .03125, 0, 0., 0, 120);
                  }
               }
            }
         }
      }
      return 0;
   }
   if (argc > 1) {
      Loss loss;
      loss.rounding = std::stoul(argv[1]);
      unsigned limits = argc > 2 ? std::stoul(argv[2]) : 0;
      double precision = argc > 3 ? std::stod(argv[3]) : 0.;
      unsigned strat = argc > 4 ? std::stoul(argv[4]) : 0;
      unsigned budget = argc > 5 ? std::stoul(argv[5]) : 120;
      loss.correlation = argc > 6 ? std::stod(argv[6]) : 0.;
      double x = argc > 7 ? std::stod(argv[7]) : .00323;
      double step = argc > 8 ? std::stod(argv[8]) : .03125;
      loss.model = argc > 9 ? std::stoul(argv[9]) : 1;
      Run(0, loss, x, step, limits, precision, strat, budget);
      loss.Reset();
      RunWrapper(loss, x, step, limits, precision, strat, budget);
      return 0;
   }
   std::mt19937 engine(749309);
   auto uniform = [&] { return double(engine()) / std::mt19937::max(); };
   for (unsigned id = 0; id < 6000; ++id) {
      Loss loss;
      const unsigned limits = id % 4;
      const bool contour = id % 5 == 0;
      loss.rounding = (id / 4) % 3;
      loss.model = (id / 12) % 4;
      loss.correlation = (2. * uniform() - 1.) * (id % 9 == 0 ? 1.1 : .22);
      loss.offset = std::exp2(2. + 10. * uniform());
      loss.scale = std::exp2(-2. + 4. * uniform());
      loss.up = std::exp2(-1. + 2. * uniform());
      double x = std::exp2(-13. + 10. * uniform());
      if (limits == 3)
         x = -x;
      const double step = std::exp2(-9. + 7. * uniform());
      constexpr std::array<double, 4> precisions{0., 1e-10, 1e-8, 1e-7};
      const double precision = precisions[(id / 96) % precisions.size()];
      const unsigned strat = (id / 24) % 4;
      const unsigned budget = id % 7 == 0 ? 25 : 180;
      std::cout << "input " << id << ' ' << loss.model << ' ' << loss.rounding << ' ' << limits << ' ' << loss.correlation
                << ' ' << loss.offset << ' ' << loss.scale << ' ' << loss.up << ' ' << x << ' ' << step << ' ' << precision
                << ' ' << strat << ' ' << budget << ' ' << contour << '\n';
      Run(id, loss, x, step, limits, precision, strat, budget, contour);
   }
}
