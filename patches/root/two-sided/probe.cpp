// Use the same physical parabola for a direct HESSE call and an independent MIGRAD fit.
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameterState.h>

#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

struct Parabola final : FCNBase {
   mutable std::vector<double> calls;

   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      calls.push_back(p[0]);
      const double d = p[0] - 1.5;
      return d * d;
   }
};

double sigma(const MnUserParameterState &state)
{
   return state.HasCovariance() ? std::sqrt(state.Covariance()(0, 0)) : std::numeric_limits<double>::quiet_NaN();
}

int main()
{
   std::cout << std::setprecision(10);
   std::cout << "upper hesse_first hesse_error hesse_sigma hesse_valid migrad_first fit_x fit_error fit_sigma valid accurate calls\n";
   for (double upper : {4., 1e6, 1e8, 1e9, 1e12, 1e14, 1e16}) {
      MnUserParameterState state;
      state.Add("x", 1.5, 0.1, 0., upper);

      Parabola direct;
      const auto h = MnHesse{}(direct, state);
      Parabola search;
      const auto minimum = MnMigrad(search, state)();
      const auto &fit = minimum.UserState();
      std::cout << upper << ' ' << direct.calls.at(0) << ' ' << h.Error(0) << ' ' << sigma(h) << ' ' << h.IsValid() << ' '
                << search.calls.at(0) << ' ' << fit.Value(0) << ' ' << fit.Error(0) << ' ' << sigma(fit) << ' ' << minimum.IsValid()
                << ' ' << minimum.HasAccurateCovar() << ' ' << minimum.NFcn() << '\n';
   }
}
