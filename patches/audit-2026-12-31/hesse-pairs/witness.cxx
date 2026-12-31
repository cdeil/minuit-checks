#include <Minuit2/FCNBase.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnUserParameterState.h>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <vector>

using namespace ROOT::Minuit2;

struct Objective : FCNBase {
   enum Model { MixedOnly, Poisson, Quadratic, Quantized };
   Model model;
   double offset;
   mutable unsigned int calls = 0;

   Objective(Model model, double offset) : model(model), offset(offset) {}
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override {
      ++calls;
      double x = p[0];
      double y = p[1];
      if (model == MixedOnly) {
         double a = x * (1. + y);
         return offset + (a * a + y * y + 0.6 * a * y);
      }
      if (model == Poisson) {
         const auto term = [](double z) { return 2. * (std::expm1(z) - z); };
         return offset + (term(x) + term(y) + term(x + y));
      }
      if (model == Quantized) {
         const double q = 1e-7;
         return q * std::round((x * x + y * y + 0.6 * x * y) / q);
      }
      return offset + (x * x + y * y + 1.99998 * x * y);
   }
};

void hesse(const char *label, Objective::Model model, double offset, double step, bool central) {
   MnStrategy strategy(1);
   strategy.SetHessianCentralFDMixedDerivatives(central);
   Objective f(model, offset);
   MnUserParameterState initial;
   initial.Add("x", 0., step);
   initial.Add("y", 0., step);
   const auto state = MnHesse(strategy)(f, initial);
   const auto &cov = state.Covariance();
   std::cout << label << ' ' << offset << ' ' << central << ' ' << state.CovarianceStatus() << ' '
             << cov(0,0) << ' ' << cov(0,1) << ' ' << cov(1,1) << ' ' << f.calls << ' ' << state.NFcn() << '\n';
}

int main() {
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(12)
             << "model offset central status C00 C01 C11 actualCalls reportedCalls\n";
   for (bool central : {false,true}) {
      hesse("mixed_only", Objective::MixedOnly, 0., 1., central);
      hesse("mixed_only", Objective::MixedOnly, 1e7, 1., central);
      hesse("poisson", Objective::Poisson, 0., 1. / std::sqrt(2.), central);
      hesse("poisson", Objective::Poisson, 1e5, 1. / std::sqrt(2.), central);
      hesse("quadratic", Objective::Quadratic, 1e7, 1., central);
      hesse("quantized", Objective::Quantized, 0., 1000., central);
   }
}
