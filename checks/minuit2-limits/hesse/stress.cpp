// At the known minimum, test sensitivity to a nuisance parameter and loss of precision.
#include <Minuit2/FCNBase.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnStrategy.h>
#include <Minuit2/MnUserParameterState.h>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Profile final : FCNBase {
   explicit Profile(std::string mode) : mode(mode) {}
   std::string mode;
   mutable int calls = 0;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override {
      ++calls;
      const double d = p[0] - 1.5;
      const double r = p.size() == 2 ? p[1] - 2 * d : 0.;
      const double cost = d * d + r * r;
      if (mode == "offset") return 1e6 + cost;
      if (mode == "rounded") return std::round(cost * 1e3) / 1e3;
      return cost;
   }
};

int main() {
   std::cout << std::setprecision(9);
   for (auto mode : {"smooth", "correlated", "central", "offset", "rounded"}) {
      for (double upper : {0., 1e9, 1e12, 1e14, 1e16}) {
         Profile f(mode);
         MnUserParameterState state;
         if (upper == 0.) state.Add("x", 1.5, 0.1);
         else state.Add("x", 1.5, 0.1, 0., upper);
         if (f.mode == "correlated" || f.mode == "central") state.Add("y", 0., 0.1);
         MnStrategy strategy(1);
         if (f.mode == "central") strategy.SetHessianCentralFDMixedDerivatives(1);
         const auto h = MnHesse{strategy}(f, state);
         std::cout << mode << '\t' << upper << '\t' << h.Error(0) << '\t'
                   << h.IsValid() << '\t' << h.HasCovariance() << '\t' << f.calls << '\n';
      }
   }
}
