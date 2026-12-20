// The same flux measurement expressed in different units, without a Python adapter.
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameterState.h>

#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Flux : FCNBase {
   explicit Flux(double unit) : unit(unit) {}
   double unit;
   mutable std::vector<double> calls;

   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      const double flux = p[0] / unit;
      calls.push_back(flux);
      const double z = (flux - 1.5) / 0.1;
      return z * z;
   }
};

double sigma(const MnUserParameterState &state, double unit)
{
   if (!state.HasCovariance())
      return std::numeric_limits<double>::quiet_NaN();
   return std::sqrt(state.Covariance()(0, 0)) / unit;
}

int main()
{
   std::cout << std::setprecision(10)
             << "bounds unit start hesse_sigma first fitted sigma valid accurate calls\n";
   for (std::string mode : {"free", "lower", "box", "wide"}) {
      for (double unit : {1.e-18, 1.e-12, 1.e-6, 1., 1.e6, 1.e12}) {
         for (double start : {1.5, 0.3}) {
            MnUserParameterState state;
            state.Add("x", 1.5 * unit, 0.1 * unit);
            if (mode == "lower")
               state.SetLowerLimit(0, 0.);
            if (mode == "box" || mode == "wide")
               state.SetLimits(0, 0., (mode == "box" ? 4. : 1.e9) * unit);

            Flux direct(unit);
            const auto h = MnHesse{}(direct, state);
            state.SetValue(0, start * unit);
            Flux fit(unit);
            const auto m = MnMigrad(fit, state)();
            std::cout << mode << ' ' << unit << ' ' << start << ' ' << sigma(h, unit) << ' ' << fit.calls.at(0)
                      << ' ' << m.UserState().Value(0) / unit << ' ' << sigma(m.UserState(), unit) << ' '
                      << m.IsValid() << ' ' << m.HasAccurateCovar() << ' ' << fit.calls.size() << '\n';
         }
      }
   }
}
