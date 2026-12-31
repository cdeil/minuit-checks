#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string_view>
#include <vector>

using namespace ROOT::Minuit2;

enum class Model { LogCosh, Attenuation, Poisson };
enum class Limits { Free, Lower, Box };

struct Case {
   const char *name;
   Model model;
   Limits limits;
   double unit;
   double start;
   double weight;
   double offset;
   bool goodBaseline;
   bool goodPatched;
};

class Objective : public FCNBase {
public:
   explicit Objective(const Case &config) : fConfig(config) {}

   double Cost(double z) const
   {
      switch (fConfig.model) {
      case Model::LogCosh:
         if (std::abs(z) < 1.) {
            const double halfSinh = std::sinh(z / 2.);
            return 2. * fConfig.weight * std::log1p(2. * halfSinh * halfSinh);
         }
         return 2. * fConfig.weight * (std::abs(z) + std::log1p(std::exp(-2. * std::abs(z))) - std::log(2.));
      case Model::Attenuation: {
         const double residual = std::expm1(-z);
         return fConfig.weight * residual * residual;
      }
      case Model::Poisson:
         if (std::abs(z) < 1.e-4)
            return fConfig.weight * z * z * (1. + z / 3. * (1. + z / 4. * (1. + z / 5. * (1. + z / 6.))));
         return 2. * fConfig.weight * (std::expm1(z) - z);
      }
      std::abort();
   }

   double operator()(const std::vector<double> &x) const override { return fConfig.offset + Cost(Residual(x)); }
   double Up() const override { return 1.; }
   bool HasGradient() const override { return fConfig.model != Model::Poisson; }
   bool HasHessian() const override { return HasGradient(); }

   std::vector<double> Gradient(const std::vector<double> &x) const override
   {
      const double z = Residual(x);
      const double factor = 2. * fConfig.weight / fConfig.unit;
      if (fConfig.model == Model::LogCosh)
         return {factor * std::tanh(z)};
      return {-factor * std::exp(-z) * std::expm1(-z)};
   }

   std::vector<double> Hessian(const std::vector<double> &x) const override
   {
      const double z = Residual(x);
      const double factor = 2. * fConfig.weight / fConfig.unit / fConfig.unit;
      if (fConfig.model == Model::LogCosh) {
         const double q = std::exp(-2. * std::abs(z));
         return {factor * 4. * q / ((1. + q) * (1. + q))};
      }
      const double transmission = std::exp(-z);
      return {factor * transmission * (2. * transmission - 1.)};
   }

private:
   double Residual(const std::vector<double> &x) const { return x[0] / fConfig.unit - 1.; }
   const Case &fConfig;
};

bool Report(const Case &config, const Objective &fcn, const char *stage, const FunctionMinimum &fit)
{
   const auto &state = fit.UserState();
   const double x = state.Value(0) / config.unit;
   const double sigma = state.HasCovariance() ? std::sqrt(state.Covariance()(0, 0)) / config.unit
                                              : std::numeric_limits<double>::quiet_NaN();
   const int covariance = state.CovarianceStatus();
   std::cout << config.name << ' ' << stage << ' ' << x << ' ' << fcn.Cost(x - 1.) << ' ' << fit.IsValid()
             << ' ' << covariance << ' ' << sigma << ' ' << fit.NFcn() << '\n';
   return fit.IsValid() && covariance == 3 && std::abs(x - 1.) * std::sqrt(config.weight) < 0.02 &&
          std::abs(sigma * std::sqrt(config.weight) - 1.) < 0.02;
}

bool Run(const Case &config)
{
   Objective fcn(config);
   MnUserParameterState state;
   state.Add("x", config.start * config.unit, 0.2 * config.unit);
   if (config.limits == Limits::Lower)
      state.SetLowerLimit(0, config.model == Model::LogCosh ? -4. * config.unit : 0.);
   if (config.limits == Limits::Box)
      state.SetLimits(0, -100. * config.unit, 110. * config.unit);
   MnMigrad migrad(fcn, state, MnStrategy{2});
   const auto first = migrad();
   const bool goodFirst = Report(config, fcn, "first", first);
   const bool goodRepeat = Report(config, fcn, "repeat", migrad());
   if (!goodFirst)
      return false;
   const auto interval = MnMinos(fcn, first).Minos(0, 0, 0.01);
   const double x = first.UserState().Value(0);
   const double lower = (x + interval.Lower()) / config.unit;
   const double upper = (x + interval.Upper()) / config.unit;
   const double lowerResidual = fcn.Cost(lower - 1.) - 1.;
   const double upperResidual = fcn.Cost(upper - 1.) - 1.;
   std::cout << config.name << " MINOS " << interval.IsValid() << ' ' << lower << ' ' << upper << ' '
             << lowerResidual << ' ' << upperResidual << '\n';
   return goodRepeat && interval.IsValid() && lower < 1. && upper > 1. &&
          std::abs(lowerResidual) < 0.02 && std::abs(upperResidual) < 0.02;
}

int main(int argc, char **argv)
{
   const std::string_view expected = argc > 1 ? argv[1] : "";
   const std::string_view selected = argc > 3 ? argv[3] : "";
   if (expected != "" && expected != "base" && expected != "positive-scalar")
      return 2;
   MnPrint::SetGlobalLevel(argc > 2 ? std::atoi(argv[2]) : -1);
   std::cout << std::setprecision(12);
   const double shoulder = 1. + std::log(2.) - 1.e-9;
   const Case cases[] = {
      {"logcosh-free-1", Model::LogCosh, Limits::Free, 1., 21., 4., 0., true, false},
      {"logcosh-free-10", Model::LogCosh, Limits::Free, 10., 21., 4., 0., true, false},
      {"logcosh-lower-10", Model::LogCosh, Limits::Lower, 10., 21., 4., 0., true, true},
      {"logcosh-box-10", Model::LogCosh, Limits::Box, 10., 21., 4., 0., true, true},
      {"attenuation-lower-1", Model::Attenuation, Limits::Lower, 1., shoulder, 25., 0., true, true},
      {"attenuation-lower-1e4", Model::Attenuation, Limits::Lower, 1.e4, shoulder, 25., 0., true, false},
      {"poisson-lower-1", Model::Poisson, Limits::Lower, 1., 0.5, 4., 0., true, true},
      {"poisson-lower-1e9", Model::Poisson, Limits::Lower, 1.e9, 0.5, 4., 0., false, true},
      {"poisson-offset-1e9", Model::Poisson, Limits::Lower, 1.e9, 0.99, 4., 1.e4, false, false},
   };
   std::cout << "# case stage x/unit excess valid covariance sigma/unit calls\n"
                "# case MINOS valid lower/unit upper/unit lower_level_error upper_level_error\n";
   bool matched = true;
   bool ran = false;
   for (const auto &config : cases) {
      if (!selected.empty() && selected != config.name)
         continue;
      ran = true;
      const bool good = Run(config);
      if (!expected.empty() && good != (expected == "base" ? config.goodBaseline : config.goodPatched)) {
         std::cerr << config.name << " did not match the quality criterion for " << expected << '\n';
         matched = false;
      }
   }
   if (!ran)
      return 2;
   return matched ? 0 : 1;
}
