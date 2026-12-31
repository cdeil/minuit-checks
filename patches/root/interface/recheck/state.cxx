#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPrint.h>

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

struct Bowl : FCNBase {
   double Up() const override { return up; }
   double operator()(const std::vector<double> &p) const override
   {
      trace.push_back(p);
      const double x = p[0] - center;
      const double y = p[2] + 0.3;
      return 2. * x * x + 0.6 * x * y + 3. * y * y + 0.25 * p[1] + p[3];
   }
   double up = 1.;
   double center = 0.25;
   mutable std::vector<std::vector<double>> trace;
};

MnUserParameterState MakeStart(double x, double y, int limits)
{
   MnUserParameterState state;
   state.Add("x", x, 0.3);
   state.Add("fixed", 0.4, 0.3, -1., 1.);
   state.Fix(1);
   state.Add("y", y, 0.3);
   state.Add("constant", 0.2);
   if (limits == 1) {
      state.SetLowerLimit(0, -4.);
      state.SetUpperLimit(2, 4.);
   } else if (limits == 2) {
      state.SetLimits(0, -3., 3.);
      state.SetLimits(2, -3., 3.);
   }
   return state;
}

#ifdef CHECK_RESTORE
MnUserParameterState Restore(const MnUserParameterState &state, bool keepTransformation = false)
{
#ifdef CHECK_RESTORED
   std::vector<unsigned int> mapping;
   for (unsigned int i = 0; i < state.VariableParameters(); ++i)
      mapping.push_back(state.ExtOfInt(i));
   const auto &source = state.Trafo();
   auto trafo = keepTransformation ? source : MnUserTransformation(source.Parameters(), mapping,
                                                                    source.InitialParValues(), source.Precision().Eps());
   return {trafo, state.IntParameters(), state.Covariance(), state.IntCovariance(), state.HasCovariance(),
           state.CovarianceStatus(), state.Fval(), state.Edm(), state.NFcn(), state.IsValid()};
#else
   MnUserTransformation trafo = keepTransformation ? state.Trafo() : MnUserTransformation(state.MinuitParameters());
   trafo.SetPrecision(state.Precision().Eps());
   return {MnUserParameters(trafo), state.IntParameters(), state.Covariance(), state.IntCovariance(),
           state.HasCovariance(), state.CovarianceStatus(), state.Fval(), state.Edm(), state.NFcn(), state.IsValid()};
#endif
}
#endif

struct HesseBowl : FCNBase {
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override { return offset + std::pow(p[0] - center, 2); }
   bool HasGradient() const override { return true; }
   std::vector<double> Gradient(const std::vector<double> &p) const override { return {2. * (p[0] - center)}; }
   bool HasHessian() const override { return true; }
   std::vector<double> Hessian(const std::vector<double> &) const override { return {2.}; }
   double center = 1.;
   double offset = 0.;
};

#ifdef CHECK_MINIMUM
struct MinimumChecks {
   unsigned count = 0;
   double positionError = 0.;
   double covarianceError = 0.;
   double hesseError = 0.;
   double minosError = 0.;
   unsigned validMinos = 0;
   unsigned validHesse = 0;

   void Check(const Bowl &fcn, const FunctionMinimum &fit)
   {
      const auto &state = fit.UserState();
      FunctionMinimum external(state, fit.Fval(), fit.Edm(), fit.Up());
      for (unsigned i = 0; i < state.VariableParameters(); ++i) {
         const unsigned ext = state.ExtOfInt(i);
         positionError = std::max(positionError, std::abs(state.Value(ext) - external.UserState().Value(ext)));
      }
      for (unsigned i = 0; i < state.Covariance().size(); ++i)
         covarianceError = std::max(covarianceError,
                                    std::abs(state.Covariance().Data()[i] - external.UserCovariance().Data()[i]));

      const auto reference = MnMinos(fcn, fit).Minos(0);
      const auto imported = MnMinos(fcn, external).Minos(0);
      if (reference.IsValid() && imported.IsValid()) {
         ++validMinos;
         minosError = std::max({minosError, std::abs(reference.Lower() - imported.Lower()),
                                std::abs(reference.Upper() - imported.Upper())});
      }

      const MnUserParameterState values(state.Parameters());
      FunctionMinimum withoutCovariance(values, fit.Fval(), fit.Edm(), fit.Up());
      MnHesse{}(fcn, withoutCovariance);
      if (withoutCovariance.IsValid() && withoutCovariance.HasValidCovariance()) {
         ++validHesse;
         for (unsigned i = 0; i < state.Covariance().size(); ++i)
            hesseError = std::max(hesseError, std::abs(state.Covariance().Data()[i] -
                                                      withoutCovariance.UserCovariance().Data()[i]));
      }
      ++count;
   }

   void Report() const
   {
      std::cout << "minimum corpus=" << count << " max_value_delta=" << positionError
                << " max_covariance_delta=" << covarianceError << " comparable_hesse=" << validHesse
                << " max_hesse_covariance_delta=" << hesseError << " comparable_minos=" << validMinos
                << " max_minos_endpoint_delta=" << minosError << '\n';
   }
};
#endif

void RoundTrips()
{
   unsigned count = 0;
   unsigned failures = 0;
   unsigned retained = 0;
#ifdef CHECK_MINIMUM
   MinimumChecks minimumChecks;
#endif
   for (int limits = 0; limits != 3; ++limits) {
      for (const double up : {0.5, 1., 2.}) {
         for (int trial = 0; trial != 32; ++trial) {
            Bowl fcn;
            fcn.up = up;
            auto state = MakeStart(0.18 * (trial % 8) - 0.6, 0.3 * (trial / 8) - 0.45, limits);
            auto fit = MnMigrad(fcn, state)();
            MnHesse{}(fcn, fit);
            if (!fit.IsValid() || !fit.UserState().HasCovariance()) {
               ++failures;
               continue;
            }

            state = fit.UserState();
            state.SetPrecision(1.e-10);
            fcn.center += 0.09;
            fcn.trace.clear();
            const auto followUp = MnMigrad(fcn, state)();
            std::cout << "fit " << limits << ' ' << up << ' ' << trial << ' ' << followUp.NFcn() << ' '
                      << followUp.IsValid() << ' ' << followUp.Fval() << ' ' << followUp.Edm() << ' '
                      << followUp.UserState().Value(0) << ' ' << followUp.UserState().Value(2) << '\n';
            ++count;
#ifdef CHECK_RESTORE
            const auto trace = fcn.trace;
            fcn.trace.clear();
            const auto repeated = MnMigrad(fcn, Restore(state))();
            retained += fcn.trace == trace && repeated.NFcn() == followUp.NFcn() &&
                        repeated.Edm() == followUp.Edm() && repeated.Fval() == followUp.Fval() &&
                        repeated.IsValid() == followUp.IsValid() &&
                        repeated.UserCovariance().Data() == followUp.UserCovariance().Data();
#endif
#ifdef CHECK_MINIMUM
            fcn.center -= 0.09;
            minimumChecks.Check(fcn, fit);
#endif
         }
      }
   }
   std::cout << "corpus=" << count << " initial_failures=" << failures << " restore_trace_retained=" << retained
             << '\n';
#ifdef CHECK_MINIMUM
   minimumChecks.Report();
#endif
}

void EdgeCases()
{
   Bowl fcn;
   auto changed = MakeStart(0.4, -0.3, 0);
   changed.SetValue(1, 5.);
   MnMigrad(fcn, changed)();
   std::cout << "fixed original reported=" << changed.Value(1) << " cache=" << changed.Trafo().InitialParValues()[1]
             << " callback=" << fcn.trace.front()[1] << '\n';

   MnUserParameters parameters;
   parameters.Add("a", 0., 1.);
   parameters.Add("fixed", 0., 1.);
   parameters.Fix(1);
   parameters.Add("b", 0., 1.);
   MnUserCovariance fullCovariance(3);
   fullCovariance(0, 0) = 1.;
   fullCovariance(1, 1) = 4.;
   fullCovariance(2, 2) = 9.;
   const MnUserParameterState full(parameters, fullCovariance);
   std::cout << "full covariance rows=" << full.Covariance().Nrow() << " variables=" << full.VariableParameters()
             << " has_covariance=" << full.HasCovariance() << '\n';

#ifdef CHECK_RESTORE
   for (bool keep : {false, true}) {
      fcn.trace.clear();
      auto restored = Restore(changed, keep);
      MnMigrad(fcn, restored)();
      std::cout << "fixed restored keep_trafo=" << keep << " cache=" << restored.Trafo().InitialParValues()[1]
                << " callback=" << fcn.trace.front()[1] << '\n';
   }
   try {
      Restore(full);
      std::cout << "full covariance restored\n";
   } catch (const std::invalid_argument &) {
      std::cout << "full covariance restore rejected\n";
   }
   auto duplicate = MakeStart(0.2, 0.3, 0);
   duplicate.SetName(2, "x");
   try {
      Restore(duplicate);
      std::cout << "duplicate name restored\n";
   } catch (const std::invalid_argument &) {
      std::cout << "duplicate name restore rejected\n";
   }
#endif

#ifdef CHECK_MINIMUM
   const FunctionMinimum fromFull(full, 0., 0., 1.);
   std::cout << "full covariance free b=" << fromFull.UserCovariance()(1, 1)
             << " expected=" << full.Covariance()(2, 2) << '\n';

   HesseBowl quadratic;
   MnUserParameterState start;
   start.Add("positive", 0., 0.2);
   start.SetLowerLimit(0, 0.);
   // SetLimits can deliberately move the internal point away from the limit. SetValue requests the limit again.
   start.SetValue(0, 0.);
   const double fval = quadratic(start.Params());
   try {
      const FunctionMinimum atLimit(start, fval, 1., 1.);
      std::cout << "one-sided limit jacobian=" << start.Trafo().DInt2Ext(0, start.IntParameters()[0])
                << " internal_step=" << atLimit.Parameters().Dirin()(0)
                << " external_error=" << atLimit.UserState().Error(0) << " is_valid=" << atLimit.IsValid() << '\n';
   } catch (const std::invalid_argument &) {
      std::cout << "one-sided limit rejected\n";
   }

   start.RemoveLimits(0);
   quadratic.center = 0.;
   quadratic.offset = 1.e4;
   const auto beforeHesse = MnMigrad(quadratic, start)();
   auto fitted = beforeHesse;
   auto imported = FunctionMinimum(start, quadratic(start.Params()), 0., 1.);
   MnHesse{}(quadratic, fitted);
   MnHesse{}(quadratic, imported);
   const auto fromState = MnHesse{}(quadratic, start);
   std::cout << "offset hesse fitted_cov_valid=" << fitted.HasValidCovariance() << " imported_cov_valid="
             << imported.HasValidCovariance() << " imported_hesse_failed=" << imported.HesseFailed()
             << " direct_state_cov_valid=" << fromState.HasCovariance() << '\n';

   MnUserCovariance indefinite(2);
   indefinite(0, 0) = 1.;
   indefinite(1, 1) = 1.;
   indefinite(0, 1) = 2.;
   try {
      const FunctionMinimum importedIndefinite(MnUserParameterState(parameters, indefinite), 0., 0., 1.);
      std::cout << "indefinite input determinant=-3 has_posdef=" << importedIndefinite.HasPosDefCovar()
                << " is_valid=" << importedIndefinite.IsValid() << '\n';
   } catch (const std::invalid_argument &) {
      std::cout << "indefinite input rejected\n";
   }
#endif
}

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(std::numeric_limits<double>::max_digits10) << std::boolalpha;
   RoundTrips();
   EdgeCases();
}
