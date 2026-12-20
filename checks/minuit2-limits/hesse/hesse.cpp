#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameterState.h>

#include <iomanip>
#include <iostream>
#include <vector>

using namespace ROOT::Minuit2;

struct Parabola final : FCNBase {
   explicit Parabola(bool gradient) : gradient(gradient) {}
   bool gradient;
   mutable std::vector<double> calls;

   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override {
      calls.push_back(p[0]);
      const double d = p[0] - 1.5;
      return d * d;
   }
   bool HasGradient() const override { return gradient; }
   std::vector<double> Gradient(const std::vector<double> &p) const override {
      return {2 * (p[0] - 1.5)};
   }
};

int main() {
   std::cout << std::setprecision(17);
   for (double upper : {1e6, 1e8, 1e9, 1e12, 1e14, 1e16}) {
      MnUserParameterState state;
      state.Add("x", 1.5, 0.1, 0., upper);

      Parabola numerical(false);
      const auto h = MnHesse{}(numerical, state);
      std::cout << upper << ' ' << h.Error(0) << ' ' << h.IsValid();

#if STOCK
      // The standalone transformation patch does not implement a minimiser start policy.
      Parabola analytic(true);
      MnMigrad(analytic, state)();
      std::cout << ' ' << analytic.calls.at(0);
#endif
      for (double x : numerical.calls)
         std::cout << ' ' << x;
      std::cout << '\n';
   }
}
