// Calls of Minuit2 from several threads. usage: threads CASE
#include <Math/Functor.h>
#include <Math/GenAlgoOptions.h>
#include <Math/MinimizerOptions.h>
#include <Minuit2/FCNBase.h>
#include <Minuit2/FumiliMinimizer.h>
#include <Minuit2/FumiliStandardChi2FCN.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/GradientCalculator.h>
#include <Minuit2/Minuit2Minimizer.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/MnContours.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinimize.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnScan.h>
#include <Minuit2/MnSimplex.h>
#include <Minuit2/VariableMetricMinimizer.h>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <functional>
#include <map>
#include <sstream>
#include <string>
#include <thread>
#include <vector>
using namespace ROOT::Minuit2;
struct Fcn : FCNBase {
   double shift = 0;
   explicit Fcn(double s = 0) : shift(s) {}
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      double r = 0;
      for (std::size_t i = 0; i < p.size(); ++i)
         r += std::pow(p[i] - shift - .1 * i, 2) * (i + 1) + (i ? std::pow(p[i] - p[i - 1] * p[i - 1], 2) : 0);
      return r;
   }
};
struct Line : ParametricFunction {
   Line() : ParametricFunction(1) {}
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override { return p[0] + p[1] * par[0]; }
   std::vector<double> GetGradient(const std::vector<double> &) const override { return {1, par[0]}; }
};
MnUserParameterState start(int n, bool limits = false)
{
   MnUserParameterState s;
   for (int i = 0; i < n; ++i)
      if (limits) s.Add("p" + std::to_string(i), .7, .1, -2, 3); else s.Add("p" + std::to_string(i), .7, .1);
   return s;
}
void parallel(const std::function<void(int)> &f, int n = 8)
{
   std::atomic<int> ready{0};
   std::vector<std::thread> t;
   for (int i = 0; i < n; ++i)
      t.emplace_back([&, i] { ++ready; while (ready < n) {} f(i); });
   for (auto &x : t) x.join();
}
const ROOT::Math::Functor functor([](const double *p) { return std::pow(p[0] - 1, 2) + std::pow(p[1] - p[0], 2); }, 2);
void minimizer(const char *algo, int level)
{
   Minuit2Minimizer m(algo);
   m.SetPrintLevel(level);
   m.SetFunction(functor);
   m.SetVariable(0, "x", .5, .1); m.SetLimitedVariable(1, "y", .5, .1, -3, 3);
   m.Minimize(); m.Hesse(); double lo, up; m.GetMinosError(0, lo, up); unsigned n = 5; double x[5], y[5]; m.Contour(0, 1, n, x, y); n = 5; m.Scan(0, n, x, y);
}
int main(int argc, char **argv)
{
   const std::map<std::string, std::function<void()>> cases{
      {"own-everything", [] { parallel([](int i) {
         MnPrint::SetGlobalLevel(i % 5 - 1);
         for (int st = 0; st < 3; ++st) for (bool lim : {false, true}) {
            Fcn f(.1 * i); auto s = start(3, lim); MnStrategy q(st);
            auto m = MnMigrad(f, s, q)(); MnSimplex(f, s, q)(); MnMinimize(f, s, q)(); MnScan(f, s, q)(); MnHesse{q}(f, s); MnHesse{q}(f, m);
            if (m.IsValid()) { MnMinos(f, m, q).Minos(0); MnContours(f, m, q)(0, 1, 6); }
            std::ostringstream os; os << m;
         } }); }},
      {"own-minimizer", [] { parallel([](int i) { for (auto a : {"migrad", "simplex", "combined", "scan"}) minimizer(a, i % 5 - 1); }); }},
      {"own-minimizer-warm", [] { minimizer("migrad", -1); parallel([](int i) { for (auto a : {"migrad", "simplex", "combined", "scan"}) minimizer(a, i % 5 - 1); }); }},
      {"shared-const-inputs", [] { const Fcn f; const auto s = start(3, true); const MnStrategy q(2); const MnHesse h(q); const VariableMetricMinimizer v;
         parallel([&](int) { MnMigrad(f, s, q)(); h(f, s); v.Minimize(f, s, q); MnSimplex(f, s, q)(); }); }},
      {"shared-minimum-minos", [] { const Fcn f; const auto m = MnMigrad(f, start(4, true))(); parallel([&](int i) { MnMinos(f, m).Minos(i % 4); MnContours(f, m)(i % 3, 3, 5); std::ostringstream os; os << m; }); }},
      {"shared-minos-object", [] { const Fcn f; const auto m = MnMigrad(f, start(4, true))(); const MnMinos mi(f, m); parallel([&](int i) { mi.Minos(i % 4); }); }},
      {"read-invalid-minimum", [] { const Fcn f; const auto m = MnMigrad(f, start(4, true))(1); std::printf("state valid %d\n", m.IsValid()); parallel([&](int) { m.UserState().Value(0u); }); }},
      {"read-nan-minimum", [] { struct N : Fcn { double operator()(const std::vector<double> &) const override { return std::nan(""); } } f; const auto m = MnMigrad(f, start(4, true))(); parallel([&](int) { m.UserState().Value(0u); }); }},
      {"copied-minimum-hesse", [] { const Fcn f; const auto m = MnMigrad(f, start(4, true), MnStrategy(0))(); parallel([&](int) { FunctionMinimum c = m; MnHesse{}(f, c); }); std::printf("states of the original %zu\n", m.States().size()); }},
      {"options-getters", [] { parallel([](int) { ROOT::Math::MinimizerOptions::DefaultMinimizerAlgo(); ROOT::Math::MinimizerOptions::DefaultMinimizerType(); }); }},
      {"options-getters-warm", [] { ROOT::Math::MinimizerOptions::DefaultMinimizerType(); ROOT::Math::MinimizerOptions::DefaultMinimizerAlgo(); parallel([](int) { ROOT::Math::MinimizerOptions::DefaultMinimizerAlgo(); ROOT::Math::MinimizerOptions::DefaultMinimizerType(); }); }},
      {"extra-options-default", [] { parallel([](int i) { ROOT::Math::MinimizerOptions::Default("Minuit2").SetValue("GradientNCycles", 2 + i % 2); minimizer("migrad", -1); }); }},
      {"set-defaults-while-fitting", [] { minimizer("migrad", -1); parallel([](int i) { if (i == 0) ROOT::Math::MinimizerOptions::SetDefaultPrintLevel(-1); else minimizer("migrad", -1); }); }},
      {"print-filter", [] { parallel([](int i) { MnPrint::SetGlobalLevel(3); if (i == 0) for (int k = 0; k < 50; ++k) { MnPrint::AddFilter("Mn"); MnPrint::ClearFilter(); } else { Fcn f; MnMigrad(f, start(2))(); } }); }},
      {"print-prefix", [] { parallel([](int i) { MnPrint::SetGlobalLevel(3); if (i == 0) for (int k = 0; k < 50; ++k) MnPrint::ShowPrefixStack(k % 2); else { Fcn f; MnMigrad(f, start(2))(); } }); }},
      {"shared-fumili-model", [] { Line l; std::vector<double> x, y, v; for (int i = 0; i < 40; ++i) { x.push_back(i * .1); y.push_back(1 + 2 * x.back() + .1 * std::sin(i)); v.push_back(.01); }
         parallel([&](int) { FumiliStandardChi2FCN f(l, y, x, v); auto m = FumiliMinimizer().Minimize(f, start(2), MnStrategy(1), 500, .1); std::printf("fval %g\n", m.Fval()); }); }},
      {"own-fumili-model", [] { std::vector<double> x, y, v; for (int i = 0; i < 40; ++i) { x.push_back(i * .1); y.push_back(1 + 2 * x.back() + .1 * std::sin(i)); v.push_back(.01); }
         parallel([&](int) { Line l; FumiliStandardChi2FCN f(l, y, x, v); FumiliMinimizer().Minimize(f, start(2), MnStrategy(1), 500, .1); }); }},
      {"parallel-gradient", [] { std::printf("OpenMP %d\n", GradientCalculator::SetParallelOMP(true)); Fcn f; for (bool lim : {false, true}) { auto m = MnMigrad(f, start(12, lim), MnStrategy(1))(); std::printf("valid %d calls %d fval %.10g\n", m.IsValid(), m.NFcn(), m.Fval()); } }},
      {"parallel-gradient-print", [] { MnPrint::SetGlobalLevel(4); GradientCalculator::SetParallelOMP(true); Fcn f; MnMigrad(f, start(12, true), MnStrategy(1))(); }},
      {"parallel-gradient-nested", [] { GradientCalculator::SetParallelOMP(true); parallel([](int i) { Fcn f(.1 * i); MnMigrad(f, start(6), MnStrategy(1))(); }, 4); }},
      {"parallel-gradient-switch", [] { parallel([](int i) { GradientCalculator::SetParallelOMP(i % 2); Fcn f(.1 * i); MnMigrad(f, start(6), MnStrategy(1))(); }, 4); }},
   };
   if (argc < 2) { for (auto &c : cases) std::printf("%s\n", c.first.c_str()); return 0; }
   cases.at(argv[1])();
   std::printf("done\n");
}
