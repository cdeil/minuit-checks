#include <Minuit2/ContoursError.h>
#include <Minuit2/FumiliFCNBase.h>
#include <Minuit2/FumiliMinimizer.h>
#include <Minuit2/MnContours.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnScan.h>
#include <Minuit2/MnSimplex.h>

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

std::vector<std::pair<MnPrint::Verbosity, std::string>> messages;

struct Model : FumiliFCNBase {
   enum Profile { Bowl, DoubleWell, FlatX, Curved };
   explicit Model(Profile kind = Bowl) : FumiliFCNBase(2), profile(kind) {}
   double Up() const override { return 1.; }
   double Value(double x, double y) const
   {
      switch (profile) {
      case DoubleWell: return std::pow(x * x - 1., 2) + y * y;
      case FlatX: return 0.5 * (1. - std::exp(-x * x)) + y * y;
      case Curved: return 1.e-7 + x * x + std::pow(y - x * x, 2);
      case Bowl: return x * x + y * y;
      }
      return 0.;
   }
   double operator()(const std::vector<double> &p) const override
   {
      const double value = Value(p[0], p[1]);
      if (calls++ == 0) {
         first = p;
         firstValue = value;
      }
      return value;
   }
   bool HasGradient() const override { return analytical; }
   std::vector<double> Gradient(const std::vector<double> &p) const override { return {2. * p[0], 2. * p[1]}; }
   bool HasG2() const override { return analyticalG2; }
   std::vector<double> G2(const std::vector<double> &) const override { return {2., 2.}; }
   void EvaluateAll(const std::vector<double> &p) override
   {
      SetFCNValue((*this)(p));
      FumiliFCNBase::Gradient()[0] = 2. * p[0];
      FumiliFCNBase::Gradient()[1] = 2. * p[1];
      Hessian()[0] = 2.;
      Hessian()[1] = 0.;
      Hessian()[2] = 2.;
   }
   Profile profile;
   bool analytical = false;
   bool analyticalG2 = false;
   mutable unsigned calls = 0;
   mutable std::vector<double> first;
   mutable double firstValue = 0.;
};

void ShowStart(const std::string &name, const Model &fcn, const FunctionMinimum &fit)
{
   const auto &seed = fit.Seed();
   std::cout << "start " << name << " calls=" << fcn.calls << " nfcn=" << fit.NFcn() << " fval=" << fit.Fval()
             << " edm=" << fit.Edm() << " first=" << fcn.first[0] << ',' << fcn.first[1]
             << " seed_matches_first=" << (seed.Trafo()(seed.Parameters().Vec()) == fcn.first) << '\n';
#if defined(CHECK_EVALUATED_START)
   const auto &actual = seed.EvaluatedStart();
   std::cout << "diagnostic " << name << " available=" << actual.has_value()
             << " matches_callback=" << (actual && actual->fParameters == fcn.first && actual->fValue == fcn.firstValue)
             << '\n';
#elif defined(CHECK_START)
   const auto &actual = seed.EvaluatedStart();
   std::cout << "diagnostic " << name << " available=" << actual.has_value()
             << " matches_callback=" << (actual && seed.Trafo()(actual->Vec()) == fcn.first &&
                                          actual->Fval() == fcn.firstValue) << '\n';
#endif
}

void Start()
{
   MnUserParameterState state;
   state.Add("x", 0.1, 0.1);
   state.Add("y", 0., 0.1, 0., 1.);
   Model well(Model::DoubleWell);
   ShowStart("numerical migrad", well, MnMigrad(well, state)());

   Model analytical;
   analytical.analytical = true;
   analytical.analyticalG2 = true;
   ShowStart("analytical migrad", analytical, MnMigrad(analytical, state)());

   Model simplex;
   ShowStart("simplex", simplex, MnSimplex(simplex, state)());
   Model scan;
   ShowStart("scan", scan, MnScan(scan, state)());
   Model fumili;
   ShowStart("fumili", fumili, FumiliMinimizer{}.Minimize(fumili, state, MnStrategy{}));

   auto fixed = state;
   fixed.Fix(0);
   fixed.Fix(1);
   Model noFreeParameters;
   ShowStart("all fixed", noFreeParameters, MnMigrad(noFreeParameters, fixed)());

   fixed.SetValue(1, 5.);
   Model clampedFixed;
   ShowStart("all fixed clamped", clampedFixed, MnMigrad(clampedFixed, fixed)());
}

void Contour(const std::string &name, Model::Profile profile, unsigned requested, double box = 0., bool swap = false)
{
   MnUserParameterState state;
   const double start = profile == Model::Curved ? -2. : 0.;
   state.Add("x", start, 0.1);
   state.Add("y", start, 0.1);
   if (box != 0.) {
      state.SetLimits(0, -box, box);
      state.SetLimits(1, -box, box);
   }
   Model fcn(profile);
   const auto fit = MnMigrad(fcn, state)();
   const auto before = fcn.calls;
   const auto result = MnContours(fcn, fit).Contour(swap ? 1 : 0, swap ? 0 : 1, requested);
   double maximumCostError = 0.;
   for (const auto &point : result()) {
      const double value = swap ? fcn.Value(point.second, point.first) : fcn.Value(point.first, point.second);
      maximumCostError = std::max(maximumCostError, std::abs((value - fit.Fval()) / fcn.Up() - 1.));
   }
   std::cout << "contour " << name << " fit_valid=" << fit.IsValid() << " requested=" << requested
             << " count=" << result().size() << " max_level_error=" << maximumCostError
             << " calls=" << fcn.calls - before << " reported=" << result.NFcn() << " x_valid="
             << result.XMinosError().IsValid() << " y_valid=" << result.YMinosError().IsValid()
             << " y_minos_parameter=" << result.YMinosError().Parameter() << '\n';
#ifdef CHECK_CONTOUR
   const auto copy = result;
   auto assigned = ContoursError(result.Xpar(), result.Ypar(), result(), result.XMinosError(), result.YMinosError(),
                                 result.NFcn());
   const auto implicit = assigned.GetStatus();
   assigned(result);
   std::cout << "diagnostic " << name << " status=" << static_cast<int>(result.GetStatus())
             << " copy_preserves=" << (copy.GetStatus() == result.GetStatus())
             << " assign_preserves=" << (assigned.GetStatus() == result.GetStatus())
             << " legacy_status=" << static_cast<int>(implicit) << '\n';
#endif
}

void Warnings()
{
   MnPrint::SetGlobalLevel(1);
   unsigned valid = 0;
   unsigned gradientWarnings = 0;
   unsigned gradientOther = 0;
   unsigned searchWarnings = 0;
   unsigned calls = 0;
   double errorTotal = 0.;
   for (unsigned i = 0; i != 48; ++i) {
      Model bowl;
      bowl.analytical = true;
      MnUserParameterState state;
      state.Add("x", 0.02 * i - 0.48, 0.3);
      state.Add("y", 0.11, 0.3);
      messages.clear();
      auto fit = MnMigrad(bowl, state)();
      MnHesse{}(bowl, fit);
      valid += fit.IsValid() && fit.HasAccurateCovar();
      calls += fit.NFcn();
      errorTotal += fit.UserState().Error(0) + fit.UserState().Error(1);
      for (const auto &message : messages) {
         if (message.first != MnPrint::eWarn && message.second.find("Analytical calculator") != std::string::npos)
            ++gradientOther;
         if (message.first != MnPrint::eWarn)
            continue;
         gradientWarnings += message.second.find("Analytical calculator") != std::string::npos;
         searchWarnings += message.second.find("No improvement in line search") != std::string::npos;
      }
   }
   std::cout << "warning corpus=48 valid_accurate=" << valid << " calls=" << calls << " error_sum=" << errorTotal
             << " gradient_warnings=" << gradientWarnings << " non_warning_copies=" << gradientOther
             << " line_search_warnings=" << searchWarnings << '\n';
}

} // namespace

void MnPrint::Impl(Verbosity level, const std::string &message)
{
   messages.emplace_back(level, message);
}

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(std::numeric_limits<double>::max_digits10) << std::boolalpha;
   Start();
   Contour("circle", Model::Bowl, 64);
   Contour("small square", Model::Bowl, 16, 0.2);
   Contour("flat x", Model::FlatX, 16);
   Contour("flat y", Model::FlatX, 16, 0., true);
   Contour("curved", Model::Curved, 8);
   Warnings();
   if (argc > 1 && std::string(argv[1]) == "debug") {
      Model bowl;
      bowl.analytical = true;
      MnUserParameterState state;
      state.Add("x", 0., 0.1);
      state.Add("y", 0.1, 0.1);
      MnPrint::SetGlobalLevel(3);
      messages.clear();
      auto minimum = MnMigrad(bowl, state)();
      MnHesse{}(bowl, minimum);
      for (const auto &message : messages) {
         if (message.second.find("Analytical calculator") != std::string::npos)
            std::cout << "diagnostic HESSE gradient comparison severity=" << static_cast<int>(message.first) << '\n';
      }
   }
}
