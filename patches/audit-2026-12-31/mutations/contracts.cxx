#include "Math/Functor.h"
#include "Minuit2/AnalyticalGradientCalculator.h"
#include "Minuit2/ContoursError.h"
#include "Minuit2/ExternalInternalGradientCalculator.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FumiliFCNBase.h"
#include "Minuit2/FumiliGradientCalculator.h"
#include "Minuit2/FumiliMinimizer.h"
#include "Minuit2/InitialGradientCalculator.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnFcn.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnSimplex.h"
#include "Minuit2/Numerical2PGradientCalculator.h"
#include "Minuit2/VariableMetricEDMEstimator.h"

#include "gtest/gtest.h"

#include <algorithm>
#include <cmath>
#include <initializer_list>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

MnAlgebraicVector Vector(std::initializer_list<double> values)
{
   return MnAlgebraicVector(std::span<const double>(values.begin(), values.size()));
}

double Square(double x)
{
   return x * x;
}

class Quadratic : public FCNBase {
public:
   double Up() const override { return 2.5; }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return Evaluate(p[0], p[1]);
   }

   // The Hessian is [[2, 1], [1, 8]] and the minimum is (1, -2).
   static double Evaluate(double x, double y)
   {
      double u = x - 1.;
      double v = y + 2.;
      return 3. + Square(u) + u * v + 4. * Square(v);
   }

   mutable unsigned int calls = 0;
};

MnUserParameters TwoParameters(double x, double y)
{
   MnUserParameters p;
   p.Add("x", x, 0.4);
   p.Add("y", y, 0.4);
   return p;
}

class BoundedDerivatives : public FCNBase {
public:
   explicit BoundedDerivatives(bool g2) : fG2(g2) {}
   double Up() const override { return 1.; }
   bool HasGradient() const override { return true; }
   bool HasG2() const override { return fG2; }
   bool HasHessian() const override { return true; }

   double operator()(const std::vector<double> &p) const override
   {
      return 7. * Square(p[0]) + Square(p[1]) + p[1] * p[2] + 4. * Square(p[2]);
   }

   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      return {14. * p[0], 2. * p[1] + p[2], p[1] + 8. * p[2]};
   }

   std::vector<double> G2(const std::vector<double> &) const override { return {14., 2., 8.}; }

   std::vector<double> Hessian(const std::vector<double> &) const override
   {
      return {14., 0., 0., 0., 2., 1., 0., 1., 8.};
   }

private:
   bool fG2;
};

TEST(MutationContracts, G2WithFixedAndBoundedParameters)
{
   MnUserParameters p;
   p.Add("fixed", 0.3);
   p.Add("upper", 0.75, 0.1);
   p.SetUpperLimit(1, 1.);
   p.Add("lower", 0.25, 0.1);
   p.SetLowerLimit(2, 0.);
   const auto internal = Vector({0.75, 0.5});
   const MinimumParameters point(internal, 0.);

   // Differentiate the external-space objective using the two explicit coordinate maps.
   auto f = [](double u, double v) {
      const double x = 2. - std::sqrt(1. + u * u);
      const double y = std::sqrt(1. + v * v) - 1.;
      return 7. * Square(0.3) + Square(x) + x * y + 4. * Square(y);
   };
   const double u = internal(0), v = internal(1), h = 1.e-4;
   const double dxx = (f(u + h, v) + f(u - h, v) - 2. * f(u, v)) / Square(h);
   const double dyy = (f(u, v + h) + f(u, v - h) - 2. * f(u, v)) / Square(h);
   const double dxy = (f(u + h, v + h) - f(u - h, v + h) - f(u + h, v - h) + f(u - h, v - h))
                      / (4. * Square(h));

   for (bool direct : {true, false}) {
      SCOPED_TRACE(direct);
      const BoundedDerivatives fcn(direct);
      const AnalyticalGradientCalculator calc(fcn, p.Trafo());
      MnAlgebraicVector g2(2);
      ASSERT_TRUE(calc.G2(point, g2));
      EXPECT_NEAR(g2(0), dxx, 1.e-6);
      EXPECT_NEAR(g2(1), dyy, 1.e-6);
      MnAlgebraicSymMatrix hessian(2);
      ASSERT_TRUE(calc.Hessian(point, hessian));
      EXPECT_NEAR(hessian(0, 0), dxx, 1.e-6);
      EXPECT_NEAR(hessian(1, 1), dyy, 1.e-6);
      EXPECT_NEAR(hessian(0, 1), dxy, 1.e-6);
   }
}

class PreviousGradient : public FCNBase {
public:
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &) const override { return 32.; }
   GradientParameterSpace gradParameterSpace() const override { return GradientParameterSpace::Internal; }

   std::vector<double> GradientWithPrevResult(const std::vector<double> &p, double *previousGrad,
                                              double *previousG2, double *previousStep, double value) const override
   {
      // The fixed entry has internal value 3: 4 - (5 - sqrt(10)) = sqrt(1 + 3²) - 1.
      EXPECT_NEAR(p[0], 3., 1.e-14);
      EXPECT_DOUBLE_EQ(p[1], 0.2);
      EXPECT_DOUBLE_EQ(value, 32.);
      EXPECT_DOUBLE_EQ(previousGrad[0], 0.);
      EXPECT_DOUBLE_EQ(previousGrad[1], 7.);
      EXPECT_DOUBLE_EQ(previousG2[1], 11.);
      EXPECT_DOUBLE_EQ(previousStep[1], 0.03);
      ++calls;
      return {0., 5.};
   }

   mutable unsigned int calls = 0;
};

TEST(MutationContracts, PreviousGradientUsesFullInternalCoordinatesAndCachedValue)
{
   MnUserParameters p;
   p.Add("fixed", 4., 0.1);
   p.SetLowerLimit(0, 5. - std::sqrt(10.));
   p.Fix(0);
   p.Add("free", 0.2, 0.1);
   const PreviousGradient fcn;
   const ExternalInternalGradientCalculator calc(fcn, p.Trafo());
   const FunctionGradient previous(Vector({7.}), Vector({11.}), Vector({0.03}));
   const auto result = calc(MinimumParameters(Vector({0.2}), 32.), previous);
   EXPECT_EQ(fcn.calls, 1u);
   EXPECT_DOUBLE_EQ(result.Grad()(0), 5.);
}

TEST(MutationContracts, NumericalGradientAndCurvatureAtNonstationaryPoint)
{
   const Quadratic fcn;
   const auto p = TwoParameters(2., -1.5);
   const auto &trafo = p.Trafo();
   const MnFcn wrapped(fcn, trafo);
   const MnStrategy strategy(2);
   const MinimumParameters point(Vector({2., -1.5}), Quadratic::Evaluate(2., -1.5));
   const auto initial = calculateInitialGradient(point, trafo, fcn.Up());
   const auto doubled = calculateInitialGradient(point, trafo, 2. * fcn.Up());
   EXPECT_DOUBLE_EQ(doubled.G2()(0), 2. * initial.G2()(0));
   EXPECT_DOUBLE_EQ(doubled.G2()(1), 2. * initial.G2()(1));

   const auto result = Numerical2PGradientCalculator(wrapped, trafo, strategy)(point, initial);
   EXPECT_NEAR(result.Grad()(0), 2.5, 1.e-7);
   EXPECT_NEAR(result.Grad()(1), 5., 1.e-7);
   EXPECT_NEAR(result.G2()(0), 2., 1.e-6);
   EXPECT_NEAR(result.G2()(1), 8., 1.e-6);
   EXPECT_EQ(wrapped.NumOfCalls(), fcn.calls);
}

TEST(MutationContracts, NumericalGradientRefinesItsStep)
{
   struct FCN final : FCNBase {
      double Up() const override { return 1.; }
      double operator()(const std::vector<double> &p) const override { return Square(Square(p[0] + 1.)); }
   } fcn;
   MnUserParameters p;
   p.Add("x", 0.25, 0.1);
   const auto &trafo = p.Trafo();
   const MnFcn wrapped(fcn, trafo);
   const MnStrategy strategy(2);
   const MinimumParameters point(Vector({0.25}), Square(Square(1.25)));
   const FunctionGradient previous(Vector({0.}), Vector({1.}), Vector({0.9}));
   const auto gradient = Numerical2PGradientCalculator(wrapped, trafo, strategy)(point, previous);
   EXPECT_NEAR(gradient.Grad()(0), 4. * 1.25 * 1.25 * 1.25, 0.003);
}

TEST(MutationContracts, NumericalGradientResolvesLargeObjectiveOffset)
{
   struct FCN final : FCNBase {
      double Up() const override { return 1.; }
      double operator()(const std::vector<double> &p) const override { return 1.e14 + Square(p[0]); }
   } fcn;
   MnUserParameters p;
   p.Add("x", 0.1, 0.1);
   const auto &trafo = p.Trafo();
   const MnFcn wrapped(fcn, trafo);
   const MnStrategy strategy(2);
   const MinimumParameters point(Vector({0.1}), 1.e14 + Square(0.1));
   const FunctionGradient previous(Vector({0.}), Vector({2.}), Vector({0.1}));
   const auto gradient = Numerical2PGradientCalculator(wrapped, trafo, strategy)(point, previous);
   EXPECT_NEAR(gradient.Grad()(0), 0.2, 0.015);
}

TEST(MutationContracts, EdmOfQuadraticsAwayFromMinimum)
{
   const VariableMetricEDMEstimator estimate;
   MnAlgebraicSymMatrix scalar(1);
   scalar(0, 0) = 0.25;
   EXPECT_DOUBLE_EQ(estimate.Estimate(FunctionGradient(Vector({4.})), MinimumError(scalar, 0.)), 2.);

   // An exact Newton model predicts a decrease of u² + uv + 4v² for the displaced point.
   MnAlgebraicSymMatrix inverse(2);
   inverse(0, 0) = 8. / 15.;
   inverse(0, 1) = -1. / 15.;
   inverse(1, 1) = 2. / 15.;
   const double edm = estimate.Estimate(FunctionGradient(Vector({2.5, 5.})), MinimumError(inverse, 0.));
   EXPECT_DOUBLE_EQ(edm, Quadratic::Evaluate(2., -1.5) - 3.);
}

TEST(MutationContracts, NumericalHesseOfCorrelatedQuadratic)
{
   for (bool central : {false, true}) {
      SCOPED_TRACE(central);
      const Quadratic fcn;
      MnStrategy strategy(1);
      strategy.SetHessianCentralFDMixedDerivatives(central);
      const auto p = TwoParameters(2., -1.5);
      const auto state = MnHesse(strategy)(fcn, MnUserParameterState(p));
      ASSERT_TRUE(state.IsValid());
      ASSERT_TRUE(state.HasCovariance());
      const auto covariance = state.Covariance();
      const double factor = 2. * fcn.Up() / 15.;
      EXPECT_NEAR(covariance(0, 0), 8. * factor, 1.e-5);
      EXPECT_NEAR(covariance(0, 1), -factor, 1.e-5);
      EXPECT_NEAR(covariance(1, 1), 2. * factor, 1.e-5);
      EXPECT_NEAR(state.Edm(), Quadratic::Evaluate(2., -1.5) - 3., 1.e-5);
      EXPECT_EQ(state.NFcn(), fcn.calls);
   }
}

TEST(MutationContracts, ContourCoordinatesLevelSpacingAndCalls)
{
   const Quadratic fcn;
   MnMigrad fit(fcn, TwoParameters(2., -1.5));
   const auto minimum = fit();
   ASSERT_TRUE(minimum.IsValid());
   const auto before = fcn.calls;
   constexpr unsigned int n = 16;
   const auto contour = MnContours(fcn, minimum).Contour(0, 1, n);
   EXPECT_EQ(contour.NFcn(), fcn.calls - before);
   ASSERT_EQ(contour().size(), n);

   std::vector<double> angles;
   for (const auto &[x, y] : contour()) {
      EXPECT_NEAR(Quadratic::Evaluate(x, y), 3. + fcn.Up(), 0.02 * fcn.Up());
      // Map the ellipse to a unit circle to test its coverage independent of the axis scales.
      const double dx = std::sqrt(15.) / 4. * (x - 1.);
      const double dy = 2. * (y + 2. + (x - 1.) / 8.);
      angles.push_back(std::atan2(dy, dx));
   }
   std::sort(angles.begin(), angles.end());
   angles.push_back(angles.front() + 2. * std::acos(-1.));
   for (unsigned int i = 1; i < angles.size(); ++i)
      EXPECT_LT(angles[i] - angles[i - 1], 1.2);
}

class SkewProfile : public FCNBase {
public:
   static double Profile(double x)
   {
      return 7. + Square(x) * (1. + x * (0.3 + 0.1 * x));
   }
   double Up() const override { return 2.3; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return Profile(p[0]) + Square(p[1] - 0.8 * p[0]);
   }
   mutable unsigned int calls = 0;
};

TEST(MutationContracts, MinosAsymmetricEndpointsAndCalls)
{
   const SkewProfile fcn;
   const auto minimum = MnMigrad(fcn, TwoParameters(0.3, -0.5))(0, 0.001);
   ASSERT_TRUE(minimum.IsValid());
   EXPECT_NEAR(minimum.UserState().Value(0), 0., 0.002);
   const auto before = fcn.calls;
   const auto error = MnMinos(fcn, minimum).Minos(0);
   ASSERT_TRUE(error.IsValid());
   EXPECT_EQ(error.NFcn(), fcn.calls - before);
   EXPECT_LT(error.Lower(), 0.);
   EXPECT_GT(error.Upper(), 0.);
   const double center = minimum.UserState().Value(0);
   for (double offset : {error.Lower(), error.Upper()})
      EXPECT_NEAR(SkewProfile::Profile(center + offset) - 7., fcn.Up(), 0.025 * fcn.Up());
}

TEST(MutationContracts, MinosValidEndpointsReachTheLevelForSteepProfiles)
{
   struct FCN final : FCNBase {
      double Up() const override { return level; }
      double operator()(const std::vector<double> &p) const override
      {
         ++calls;
         return Profile(p[0]);
      }
      double Profile(double x) const
      {
         const double x2 = Square(x);
         return 3. + x2 * (1. + x2 * (quartic + sextic * x2));
      }
      double quartic = 0., sextic = 0., level = 1.;
      mutable unsigned int calls = 0;
   } fcn;
   struct Case {
      double quartic, sextic, level;
   };
   for (auto [quartic, sextic, level] : {Case{0., 10., 2.3}, Case{0., 50., 1.}, Case{10., 0., 10.}}) {
      SCOPED_TRACE(level);
      fcn.quartic = quartic;
      fcn.sextic = sextic;
      fcn.level = level;
      MnUserParameters p;
      p.Add("x", 0., 0.1);
      const auto minimum = MnMigrad(fcn, p)();
      ASSERT_TRUE(minimum.IsValid());
      EXPECT_NEAR(minimum.Fval(), 3., 1.e-10);
      const auto before = fcn.calls;
      const auto error = MnMinos(fcn, minimum).Minos(0);
      EXPECT_EQ(error.NFcn(), fcn.calls - before);
      ASSERT_TRUE(error.IsValid());
      for (double offset : {error.Lower(), error.Upper()})
         EXPECT_NEAR((fcn.Profile(error.Min() + offset) - 3.) / level, 1., 0.02);
   }
}

TEST(MutationContracts, MigradVerifiesCovarianceAtHighStrategy)
{
   const SkewProfile fcn;
   const auto minimum = MnMigrad(fcn, TwoParameters(0.3, -0.5), MnStrategy(2))(0, 0.001);
   ASSERT_TRUE(minimum.IsValid());
   ASSERT_TRUE(minimum.HasAccurateCovar());
   const auto &covariance = minimum.UserState().Covariance();
   EXPECT_NEAR(covariance(0, 0), fcn.Up(), 0.003);
   EXPECT_NEAR(covariance(0, 1), 0.8 * fcn.Up(), 0.003);
   EXPECT_NEAR(covariance(1, 1), (1. + Square(0.8)) * fcn.Up(), 0.003);
}

TEST(MutationContracts, MinosUpperLimitBeyondTheCrossing)
{
   const SkewProfile fcn;
   auto p = TwoParameters(0.3, -0.5);
   p.SetUpperLimit(0, 2.);
   const auto minimum = MnMigrad(fcn, p)();
   ASSERT_TRUE(minimum.IsValid());
   const auto error = MnMinos(fcn, minimum).Minos(0);
   ASSERT_TRUE(error.UpperValid());
   EXPECT_FALSE(error.AtUpperLimit());
   const double x = minimum.UserState().Value(0) + error.Upper();
   EXPECT_NEAR(SkewProfile::Profile(x) - 7., fcn.Up(), 0.025 * fcn.Up());
}

class DeeperWell : public FCNBase {
public:
   double Up() const override { return 1.; }

   double operator()(const std::vector<double> &p) const override
   {
      return Square(p[0]) - 2. * std::exp(-100. * Square(p[0] - 1.));
   }
};

TEST(MutationContracts, MinosReportsLowerObjectiveDuringScan)
{
   const DeeperWell fcn;
   MnUserParameters p;
   p.Add("x", 0., 0.1);
   const auto minimum = MnMigrad(fcn, p)();
   ASSERT_TRUE(minimum.IsValid());
   EXPECT_NEAR(minimum.Fval(), 0., 1.e-8);
   const auto error = MnMinos(fcn, minimum).Minos(0);
   EXPECT_TRUE(error.UpperNewMin());
   EXPECT_FALSE(error.UpperValid());
   EXPECT_LT(error.UpperState().Fval(), -0.9);
}

TEST(MutationContracts, FcnCallerRefreshesOnlyCoordinatesAndCountsEveryCall)
{
   const Quadratic fcn;
   auto p = TwoParameters(2., -1.5);
   p.Fix(0);
   const MnFcn transformed(fcn, p.Trafo());
   MnFcnCaller call(transformed);
   for (double y : {-1.5, -1.1, -1.1, -1.5})
      EXPECT_DOUBLE_EQ(call(Vector({y})), Quadratic::Evaluate(2., y));
   EXPECT_EQ(transformed.NumOfCalls(), 4u);
   EXPECT_EQ(fcn.calls, 4u);

   const MnFcn untransformed(fcn);
   MnFcnCaller direct(untransformed);
   EXPECT_DOUBLE_EQ(direct(Vector({2., -1.1})), Quadratic::Evaluate(2., -1.1));
   EXPECT_EQ(untransformed.NumOfCalls(), 1u);
   EXPECT_EQ(fcn.calls, 5u);
}

TEST(MutationContracts, SimplexObjectiveAndCalls)
{
   const Quadratic fcn;
   const auto start = TwoParameters(-1.8, 1.6);
   const auto minimum = MnSimplex(fcn, start)(1000, 1.e-7);
   ASSERT_TRUE(minimum.IsValid());
   const auto state = minimum.UserState();
   EXPECT_NEAR(state.Value(0), 1., 0.002);
   EXPECT_NEAR(state.Value(1), -2., 0.002);
   EXPECT_NEAR(minimum.Fval(), 3., 1.e-6);
   EXPECT_NEAR(minimum.Fval(), Quadratic::Evaluate(state.Value(0), state.Value(1)), 1.e-12);
   EXPECT_EQ(minimum.NFcn(), fcn.calls);

   const auto before = fcn.calls;
   const auto capped = MnSimplex(fcn, start)(5, 1.e-7);
   EXPECT_TRUE(capped.HasReachedCallLimit());
   EXPECT_FALSE(capped.IsValid());
   EXPECT_EQ(capped.NFcn(), fcn.calls - before);
}

TEST(MutationContracts, SimplexReportsObjectiveOfReturnedPointAfterWorseCentroid)
{
   const Quadratic fcn;
   auto p = TwoParameters(-1.8, -2.);
   p.Fix(1);
   const auto minimum = MnSimplex(fcn, p)(1000, 1.e-6);
   ASSERT_TRUE(minimum.IsValid());
   const auto &params = minimum.UserState();
   EXPECT_NEAR(minimum.Fval(), Quadratic::Evaluate(params.Value(0), params.Value(1)), 1.e-12);
}

TEST(MutationContracts, WrapperPublishesCallBudgetStatus)
{
   ROOT::Math::Functor fcn([](const double *p) { return Quadratic::Evaluate(p[0], p[1]); }, 2);
   Minuit2Minimizer fit(kMigrad);
   fit.SetFunction(fcn);
   fit.SetVariable(0, "x", -1.8, 0.2);
   fit.SetVariable(1, "y", 1.6, 0.2);
   fit.SetMaxFunctionCalls(5);
   EXPECT_FALSE(fit.Minimize());
   EXPECT_EQ(fit.Status(), 4);
}

class LinearResiduals : public FumiliFCNBase {
public:
   LinearResiduals() : FumiliFCNBase(2) {}
   double Up() const override { return 1.; }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return Square(p[0] + p[1] - 1.) + Square(p[1] - 2.);
   }

   void EvaluateAll(const std::vector<double> &p) override
   {
      const double a = p[0] + p[1] - 1.;
      const double b = p[1] - 2.;
      SetFCNValue(a * a + b * b);
      Gradient() = {2. * a, 2. * (a + b)};
      Hessian() = {2., 2., 4.};
   }

   mutable unsigned int calls = 0;
};

TEST(MutationContracts, FumiliJacobianAndMixedCurvature)
{
   LinearResiduals fcn;
   auto p = TwoParameters(0.75, 2.);
   p.SetUpperLimit(0, 1.);
   const FumiliGradientCalculator calc(fcn, p.Trafo(), 2);

   // At internal u=0.75, the upper-limit Jacobian is -0.75/1.25, and x=0.75.
   const auto gradient = calc(MinimumParameters(Vector({0.75, 2.}), 0.));
   EXPECT_NEAR(gradient.Grad()(0), -0.6 * 3.5, 1.e-12);
   EXPECT_NEAR(gradient.Grad()(1), 3.5, 1.e-12);
   EXPECT_NEAR(calc.GetHessian()(0, 0), Square(0.6) * 2., 1.e-12);
   EXPECT_NEAR(calc.GetHessian()(0, 1), -0.6 * 2., 1.e-12);
   EXPECT_NEAR(calc.GetHessian()(1, 1), 4., 1.e-12);
}

TEST(MutationContracts, FumiliPublishesBudgetFailure)
{
   LinearResiduals fcn;
   const auto p = TwoParameters(0.7, -0.3);
   FumiliMinimizer solver;
   solver.SetMethod("tr");
   constexpr unsigned int budget = 3;
   const auto capped = solver.Minimize(fcn, MnUserParameterState(p), MnStrategy(0), budget, 0.01);
   EXPECT_FALSE(capped.IsValid());
   EXPECT_TRUE(capped.HasReachedCallLimit());
   EXPECT_EQ(capped.NFcn(), fcn.calls);
   EXPECT_LE(fcn.calls, budget);
}

} // namespace
