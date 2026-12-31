// For each condition that changes how a fit result has to be read: what does a user of Minuit2Minimizer
// get as data, and which messages pass at the default print level (0) and at level 1?
// Defining MnPrint::Impl here replaces the sink of the library.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnUserParameterState.h"
#include "Math/Functor.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <functional>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;
static std::vector<std::string> gLog;
void MnPrint::Impl(MnPrint::Verbosity level, const std::string &s)
{
   gLog.push_back(std::string(1, "EWIDT"[static_cast<int>(level)]) + " " + s.substr(0, s.find('\n')));
}

using Fcn = std::function<double(const double *)>;
struct Case {
   const char *name;
   Fcn f;
   std::vector<double> start;
   std::function<void(Minuit2Minimizer &)> setup;
   std::function<std::string(Minuit2Minimizer &)> run;
   const char *type = "migrad";
};

int main()
{
   std::setvbuf(stdout, nullptr, _IONBF, 0);
   const double inf = std::numeric_limits<double>::infinity();
   (void)inf;
   auto minimize = [](Minuit2Minimizer &m) { return std::string("Minimize=") + (m.Minimize() ? "true" : "false"); };
   auto minosX = [](Minuit2Minimizer &m) {
      m.Minimize();
      gLog.clear();
      double lo, up;
      bool ok = m.GetMinosError(0, lo, up);
      char b[200];
      std::snprintf(b, 200, "GetMinosError=%s low=%.4g up=%.4g hesse=%.4g MinosStatus=%d", ok ? "true" : "false", lo, up,
                    m.Errors()[0], m.MinosStatus());
      return std::string(b);
   };
   auto hesseOnly = [](Minuit2Minimizer &m) {
      bool ok = m.Hesse();
      char b[200];
      std::snprintf(b, 200, "Hesse=%s err=%.4g,%.4g", ok ? "true" : "false", m.Errors()[0], m.Errors()[1]);
      return std::string(b);
   };
   auto none = [](Minuit2Minimizer &) {};
   auto bowl = [](const double *x) { return x[0] * x[0] + x[1] * x[1]; };
   std::vector<Case> cases{
      {"good fit", bowl, {1, 1}, none, minimize},
      {"call limit", [](const double *x) { return 100 * std::pow(x[1] - x[0] * x[0], 2) + std::pow(1 - x[0], 2); },
       {-1.2, 1}, [](auto &m) { m.SetMaxFunctionCalls(30); }, minimize},
      {"parameter 1 not used by the function", [](const double *x) { return x[0] * x[0]; }, {1, 1}, none, minimize},
      {"HESSE at a saddle, diagonal", [](const double *x) { return x[1] * x[1] - x[0] * x[0]; }, {0, 0}, none, hesseOnly},
      {"HESSE at a saddle, correlated", [](const double *x) { return x[0] * x[0] + 3 * x[0] * x[1] + x[1] * x[1]; }, {0, 0}, none, hesseOnly},
      {"offset 1e12, EDM below rounding", [](const double *x) { return 1e12 + x[0] * x[0] + x[1] * x[1]; }, {1, 1}, none, minimize},
      {"function is NaN on part of the range", [](const double *x) { return x[0] < 0.5 ? x[0] * 0 + std::sqrt(-1.) : std::pow(x[0] - 0.4, 2) + x[1] * x[1]; }, {1, 1}, none, minimize},
      {"start value outside the limits", bowl, {5, 1}, [](auto &m) { m.SetLimitedVariable(0, "x0", 5, .1, -1, 1); }, minimize},
      {"step size 0: parameter becomes constant", bowl, {1, 1}, none, minimize},
      {"minimum at a limit", bowl, {1, 1}, [](auto &m) { m.SetLowerLimitedVariable(0, "x0", 1, .1, .5); }, minimize},
      {"MINOS side at a limit", bowl, {.4, 1}, [](auto &m) { m.SetLowerLimitedVariable(0, "x0", .4, .1, -.3); }, minosX},
      {"MINOS call limit", [](const double *x) { return x[0] * x[0] + std::pow(x[1] - x[0], 4) + .01 * x[1] * x[1]; }, {1, 1}, none,
       [](Minuit2Minimizer &m) { m.Minimize(); gLog.clear(); m.SetMaxFunctionCalls(5); double lo, up; bool ok = m.GetMinosError(0, lo, up);
          char b[200]; std::snprintf(b, 200, "GetMinosError=%s low=%.4g up=%.4g hesse=%.4g MinosStatus=%d", ok ? "true" : "false", lo, up, m.Errors()[0], m.MinosStatus()); return std::string(b); }},
      {"MINOS finds a lower minimum", [](const double *x) { return std::pow(x[0] * x[0] - 1, 2) + .3 * x[0] + x[1] * x[1]; }, {1, 1}, none, minosX},
      {"MINOS side does not exist (flat wing)", [](const double *x) { return x[0] * x[0] / (1 + 2 * x[0] * x[0]) + x[1] * x[1]; }, {.1, .1}, none, minosX},
      {"contour clipped by limits", [](const double *x) { return std::pow(x[0] - .1, 2) + x[1] * x[1]; }, {.1, 0},
       [](auto &m) { m.SetLimitedVariable(0, "x0", .1, .1, 0, .2); m.SetLimitedVariable(1, "x1", 0, .1, -.2, .2); },
       [](Minuit2Minimizer &m) { m.Minimize(); gLog.clear(); unsigned n = 16; std::vector<double> x(16), y(16); bool ok = m.Contour(0, 1, n, x.data(), y.data());
          return std::string("Contour=") + (ok ? "true" : "false") + " n=" + std::to_string(n); }},
      {"MIGRAD fails, SIMPLEX retry", [](const double *x) { return std::abs(x[0]) + std::abs(x[1] - x[0]) ; }, {1, 3}, none, minimize, "minimize"},
      {"starting covariance not pos. def.", bowl, {1, 1},
       [](auto &m) { double c[4] = {1, 5, 5, 1}; static_cast<ROOT::Math::Minimizer &>(m).SetCovariance(std::span<const double>(c, 4), 2); }, minimize},
      {"starting covariance gives a negative EDM", bowl, {1, -1},
       [](auto &m) { double c[4] = {1, 5, 5, 1}; static_cast<ROOT::Math::Minimizer &>(m).SetCovariance(std::span<const double>(c, 4), 2); }, minimize},
      {"constant function", [](const double *) { return 3.; }, {1, 1}, none, minimize},
   };
   // a gradient that is wrong by a factor in the second component
   auto wrongGrad = [](const double *x, double *g) { g[0] = 2 * x[0]; g[1] = 2 * x[1] - 3; };
   cases.push_back({"supplied gradient is wrong", bowl, {1, 1}, none, minimize});
   for (auto &c : cases) {
      std::printf("\n### %s\n", c.name);
      for (int level : {0, 1}) {
         gLog.clear();
         Minuit2Minimizer m(c.type);
         m.SetPrintLevel(level);
         m.SetErrorDef(1);
         m.SetMaxFunctionCalls(0);
         m.SetTolerance(.1);
         ROOT::Math::Functor f(c.f, 2);
         ROOT::Math::GradFunctor gf(c.f, 2, wrongGrad);
         if (std::string(c.name) == "supplied gradient is wrong")
            m.SetFunction(static_cast<const ROOT::Math::IMultiGenFunction &>(gf));
         else
            m.SetFunction(f);
         for (int i = 0; i < 2; ++i)
            m.SetVariable(i, "x" + std::to_string(i), c.start[i], std::string(c.name).rfind("step size 0", 0) == 0 && i == 0 ? 0. : .1);
         std::ostringstream sink;
         auto *old = std::cout.rdbuf(sink.rdbuf());
         c.setup(m);
         std::string r = c.run(m);
         std::cout.rdbuf(old);
         std::string txt;
         // repeated messages once, with their number
         for (std::size_t i = 0; i < gLog.size(); ++i) {
            std::size_t n = std::count(gLog.begin(), gLog.end(), gLog[i]);
            if (std::find(gLog.begin(), gLog.begin() + i, gLog[i]) == gLog.begin() + i)
               txt += "\n      " + (n > 1 ? std::to_string(n) + " x " : std::string()) + gLog[i];
         }
         if (level == 0)
            std::printf("   data: %s Status=%d CovMatrixStatus=%d X=%.4g,%.4g F=%.6g Edm=%.3g\n", r.c_str(), m.Status(), m.CovMatrixStatus(),
                        m.X() ? m.X()[0] : NAN, m.X() ? m.X()[1] : NAN, m.MinValue(), m.Edm());
         std::printf("   level %d: %zu messages%s\n", level, gLog.size(), txt.c_str());
      }
   }
}
