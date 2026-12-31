#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnSimplex.h"

#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

class Coupled : public FCNBase {
public:
   mutable double seen = 0.;
   mutable unsigned int calls = 0;
   mutable unsigned int nonfinite = 0;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      seen = p.at(0);
      if (!std::isfinite(p[0]) || !std::isfinite(p.at(1)))
         ++nonfinite;
      const double d = p[1] - p[0];
      return d * d;
   }
};

void FixedLimits()
{
   for (int operation = 0; operation < 5; ++operation) {
      MnUserParameterState state;
      if (operation <= 1)
         state.Add("fixed", operation == 0 ? 5. : 0., 0.1, -1., 1.);
      else
         state.Add("fixed", 5., 0.1);
      state.Add("free", 0., 0.1);
      state.Fix(0);
      switch (operation) {
      case 0:
         break;
      case 1:
         state.SetValue(0, 5.);
         break;
      case 2:
         state.SetLimits(0, -1., 1.);
         break;
      case 3:
         state.SetUpperLimit(0, 1.);
         break;
      case 4:
         state.SetLowerLimit(0, 10.);
         break;
      }
      Coupled fcn;
      const auto fit = MnMigrad(fcn, state)();
      std::cout << "fixed " << operation << ' ' << fit.IsValid() << ' ' << fit.UserState().Value(0) << ' '
                << fcn.seen << ' ' << fit.UserState().Value(1) << '\n';
   }
}

void CovarianceSqueeze()
{
   // Positive definite. The submatrix for axes a,b is [[5,-1],[-1,9]].
   // Conditioning on the middle axis instead gives [[4,-2.5],[-2.5,6.75]].
   MnUserParameterState state;
   state.Add("a", 0., 1.);
   state.Add("fixed", 0., 1.);
   state.Add("b", 0., 1.);
   MnUserCovariance full(3);
   full(0, 0) = 5.;
   full(0, 1) = 2.;
   full(0, 2) = -1.;
   full(1, 1) = 4.;
   full(1, 2) = 3.;
   full(2, 2) = 9.;

   auto fixedAfter = state;
   fixedAfter.AddCovariance(full);
   fixedAfter.Fix(1);
   state.Fix(1);
   state.AddCovariance(full);
   auto printInternal = [](const char *name, const MnUserParameterState &s) {
      const auto &c = s.IntCovariance();
      std::cout << name << ' ' << c(0, 0) << ' ' << c(0, 1) << ' ' << c(1, 1) << '\n';
   };
   printInternal("fix-after-covariance", fixedAfter);
   printInternal("fix-before-covariance", state);
#ifdef CHECK_IMPORT
   try {
      const FunctionMinimum fromFull(state, 0., 0., 1.);
      printInternal("import-full", fromFull.UserState());
   } catch (const std::invalid_argument &) {
      std::cout << "import-full rejected\n";
   }
#endif
}

void MinosWithoutCovariance()
{
   class Bowl : public FCNBase {
   public:
      mutable unsigned int nonfinite = 0;
      mutable unsigned int calls = 0;
      double Up() const override { return 1.; }
      double operator()(const std::vector<double> &p) const override
      {
         ++calls;
         if (!std::isfinite(p[0]) || !std::isfinite(p[1]))
            ++nonfinite;
         const double nuisance = p[1] - 0.5 * p[0];
         return p[0] * p[0] + nuisance * nuisance;
      }
   } fcn;
   for (bool fixed : {false, true}) {
      MnUserParameterState state;
      state.Add("x", 0.7, 0.3);
      state.Add("y", 0.1, 0.3);
      if (fixed) {
         state.SetValue(1, 0.);
         state.Fix(1);
      }
      const auto fit = MnSimplex(fcn, state)(0, 1.e-10);
      fcn.nonfinite = fcn.calls = 0;
      const auto profile = MnMinos(fcn, fit).Minos(0);
      std::cout << "minos " << fixed << ' ' << fit.IsValid() << ' ' << fit.HasCovariance() << ' '
                << profile.IsValid() << ' ' << fcn.calls << ' ' << fcn.nonfinite;
      if (profile.IsValid())
         std::cout << ' ' << fit.UserState().Value(0) + profile.Lower() << ' '
                   << fit.UserState().Value(0) + profile.Upper();
      std::cout << '\n';
   }
}

#ifdef CHECK_IMPORT
void ImportFixedAndDuplicate()
{
   MnUserParameterState state;
   state.Add("fixed", 5., 0.1, -1., 1.);
   state.Fix(0);
   state.Add("free", 5., 0.1);
   try {
      const FunctionMinimum result(state, 0., 0., 1.);
      std::cout << "import-fixed " << result.IsValid() << ' ' << result.UserState().Value(0) << ' '
                << result.UserState().Parameter(0).UpperLimit() << '\n';
   } catch (const std::invalid_argument &) {
      std::cout << "import-fixed rejected\n";
   }
   state.SetValue(0, 0.);
   state.SetName(1, "fixed");
   try {
      const FunctionMinimum duplicate(state, 0., 0., 1.);
      std::cout << "import-duplicate " << duplicate.IsValid() << ' ' << duplicate.UserState().Params().size() << ' '
                << state.Params().size() << '\n';
   } catch (const std::invalid_argument &) {
      std::cout << "import-duplicate rejected\n";
   }
}

void ImportHesse()
{
   class Offset : public FCNBase {
   public:
      explicit Offset(double offset) : fOffset(offset) {}
      mutable unsigned int hessians = 0;
      double Up() const override { return 1.; }
      bool HasGradient() const override { return true; }
      bool HasHessian() const override { return true; }
      double operator()(const std::vector<double> &p) const override
      {
         return fOffset + p[0] * p[0];
      }
      std::vector<double> Gradient(const std::vector<double> &p) const override { return {2. * p[0]}; }
      std::vector<double> Hessian(const std::vector<double> &) const override
      {
         ++hessians;
         return {2.};
      }

   private:
      double fOffset;
   };
   for (double offset : {0., 1.e8, 1.e16})
      for (double step : {0.01, 0.1, 1.}) {
         Offset fcn(offset);
         MnUserParameterState state;
         state.Add("x", 0., step);
         auto direct = MnHesse{}(fcn, state);
         FunctionMinimum minimum(state, offset, 0., 1.);
         const auto before = fcn.hessians;
         MnHesse{}(fcn, minimum);
         std::cout << "import-hesse " << offset << ' ' << step << ' ' << direct.Error(0) << ' '
                   << direct.HasCovariance() << ' ' << minimum.UserState().Error(0) << ' '
                   << minimum.HasAccurateCovar() << ' ' << fcn.hessians - before << '\n';
      }
}

void ImportScaledCovariance()
{
   // For J = 1e155, J_i J_j overflows
   // even though the inverse Hessian and external covariance are finite.
   for (double derivative : {1.e-150, 1.e-125, 1.e125, 1.e150, 1.e154, 1.e155}) {
      MnUserParameterState state;
      state.Add("x", 0., derivative * 0.1, -derivative, derivative);
      MnUserCovariance cov(1);
      cov(0, 0) = derivative * (0.01 * derivative);
      state.AddCovariance(cov);
      try {
         const FunctionMinimum imported(state, 0., 0., 1.);
         std::cout << "import-scale " << derivative << ' ' << cov(0, 0) << ' '
                   << imported.Error().InvHessian()(0, 0) << ' ' << imported.UserCovariance()(0, 0) << '\n';
      } catch (const std::invalid_argument &) {
         std::cout << "import-scale " << derivative << ' ' << cov(0, 0) << " rejected\n";
      }
   }
}
#endif

#ifdef CHECK_RESTORE
void RestorePackedStorage()
{
   // The row count of a moved-from covariance remains 1 in this build. A
   // restore call can check packed size without indexing that source object.
   MnUserParameterState state;
   state.Add("x", 0., 0.1);
   MnUserCovariance source(1);
   source(0, 0) = 1.;
   const auto moved = std::move(source);
   std::cout << "restoration-input " << source.Nrow() << ' ' << source.Data().size() << ' '
             << moved.Data().size() << '\n';
   try {
      const MnUserParameterState restored(state.Trafo(), state.IntParameters(), moved, source, true, 1,
                                          0., 0., 0, true);
      std::cout << "restoration-accepted " << restored.HasCovariance() << ' '
                << restored.IntCovariance().Data().size() << '\n';
   } catch (const std::invalid_argument &) {
      std::cout << "restoration-rejected\n";
   }
}
#endif

#ifdef CHECK_EQUALITY
void SignedZero()
{
   class ZeroBowl : public FCNBase {
   public:
      double Up() const override { return 1.; }
      double operator()(const std::vector<double> &p) const override
      {
         const double d = p[1] - std::copysign(1., p[0]);
         return d * d;
      }
   } fcn;
   MnUserParameterState positive;
   positive.Add("fixed", 0.);
   positive.Add("x", 0., 0.1);
   auto negative = positive;
   negative.SetValue(0, -0.);
   const auto a = MnMigrad(fcn, positive)();
   const auto b = MnMigrad(fcn, negative)();
   std::cout << "signed-zero " << (positive == negative) << ' '
             << a.UserState().Value(1) << ' ' << b.UserState().Value(1) << '\n';
}
#endif

} // namespace

int main(int argc, char **argv)
{
   std::cout << std::setprecision(17);
   const std::string mode = argc > 1 ? argv[1] : "";
   if (mode == "fixed")
      FixedLimits();
   else if (mode == "covariance")
      CovarianceSqueeze();
   else if (mode == "minos")
      MinosWithoutCovariance();
#ifdef CHECK_IMPORT
   else if (mode == "import-fixed")
      ImportFixedAndDuplicate();
   else if (mode == "import-hesse")
      ImportHesse();
   else if (mode == "import-scale")
      ImportScaledCovariance();
#endif
#ifdef CHECK_RESTORE
   else if (mode == "restore")
      RestorePackedStorage();
#endif
#ifdef CHECK_EQUALITY
   else if (mode == "equality")
      SignedZero();
#endif
   else
      return 2;
}
