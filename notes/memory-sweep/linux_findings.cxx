// One small case per confirmed finding. usage: findings 1..7 (build with -fsanitize=address,undefined)
#include <Math/Functor.h>
#include <Math/MinimizerOptions.h>
#include <Minuit2/FCNAdapter.h>
#include <Minuit2/FumiliMinimizer.h>
#include <Minuit2/FumiliStandardChi2FCN.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/Minuit2Minimizer.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPlot.h>
#include <Minuit2/MnPrint.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <vector>
using namespace ROOT::Minuit2;
struct Line : ParametricFunction {
   Line() : ParametricFunction(1) {}
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override { return p[0] + p[1] * par[0]; }
   std::vector<double> GetGradient(const std::vector<double> &) const override { return {1, par[0]}; }
};
struct Own : FCNBase {
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override { return p[0] * p[0] + p[1] * p[1]; }
};
int main(int argc, char **argv)
{
   const int c = argc > 1 ? std::atoi(argv[1]) : 1;
   long calls = 0;
   ROOT::Math::Functor f([&](const double *p) { if (++calls > 2000) throw std::runtime_error("stopped after 2000 calls"); return p[0] * p[0] + p[1] * p[1]; }, 2);
   Minuit2Minimizer m("migrad");
   m.SetPrintLevel(-1);
   m.SetFunction(f);
   m.SetVariable(0, "a", 1, .1);
   m.SetVariable(1, "b", 1, .1);
   double x[9], y[9];
   unsigned n = 5;
   switch (c) {
   case 1: { // FUMILI with debug output: the gradient calculator keeps references to two temporaries
      MnPrint::SetGlobalLevel(3);
      Line l;
      std::vector<double> px{0, 1, 2}, py{1, 3.1, 4.9}, v{1, 1, 1};
      FumiliStandardChi2FCN chi2(l, py, px, v);
      MnUserParameterState s;
      s.Add("a", 0, .1);
      s.Add("b", 0, .1);
      FumiliMinimizer().Minimize(chi2, s, MnStrategy(1), 100, .1);
      break;
   }
   case 2: std::printf("Scan of parameter 2 of 2: %d\n", m.Scan(2, n, x, y)); break;
   case 3: n = 0; try { std::printf("%d\n", m.Scan(0, n, x, y)); } catch (const std::exception &e) { std::printf("Scan with 0 points: %s\n", e.what()); } break;
   case 4: m.SetFCN(2, std::make_unique<Own>()); m.SetHessianFunction([](std::span<const double>, double *) { return false; }); m.Minimize(); break;
   case 5: m.FixVariable(1); m.Minimize(); std::printf("Contour with a fixed parameter: %d\n", m.Contour(0, 1, n, x, y)); break;
   case 6: { std::vector<std::pair<double, double>> p{{1, 1}, {2, std::nan("")}, {3, 3}}; MnPlot()(p); p[1] = {2, INFINITY}; MnPlot()(p); break; }
   case 7: { // a copy is not independent
      Own o; MnUserParameterState s; s.Add("a", 1, .1); s.Add("b", 1, .1);
      const auto a = MnMigrad(o, s, MnStrategy(0))(); FunctionMinimum b = a; const auto before = a.States().size(); const double e = a.UserState().Error(0u);
      MnHesse{}(o, b); std::printf("states of the original: %zu, after HESSE of the copy: %zu. Error %g, %g\n", before, a.States().size(), e, a.UserState().Error(0u)); }
   }
   std::printf("case %d ended\n", c);
}
