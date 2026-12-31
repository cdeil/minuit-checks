#include "Math/Functor.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnMigrad.h"

#include "gtest/gtest.h"

using namespace ROOT::Minuit2;

namespace {

// The starting value and zero both round to the same objective in double precision.
// The supplied gradient and curvature still give an EDM of (5e-4)^2.
double RoundedBowl(double x)
{
   return 1.e10 + x * x;
}

struct CountedBowl final : FCNBase {
   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      return RoundedBowl(x[0]);
   }
   bool HasGradient() const override { return true; }
   bool HasHessian() const override { return true; }
   std::vector<double> Gradient(const std::vector<double> &x) const override { return {2. * x[0]}; }
   std::vector<double> Hessian(const std::vector<double> &) const override { return {2.}; }
   double Up() const override { return 1.; }
   mutable unsigned int calls = 0;
};

TEST(MutationStatus, MinimumAboveMaximumEdm)
{
   const CountedBowl fcn;
   MnUserParameters p;
   p.Add("x", 5.e-4, 0.1);
   const auto minimum = MnMigrad(fcn, p)(100, 1.e-10);
   EXPECT_FALSE(minimum.IsValid());
   EXPECT_TRUE(minimum.IsAboveMaxEdm());
   EXPECT_FALSE(minimum.HasReachedCallLimit());
   EXPECT_NEAR(minimum.Edm(), 2.5e-7, 1.e-13);
   EXPECT_EQ(minimum.NFcn(), fcn.calls);
}

TEST(MutationStatus, WrapperPublishesAboveMaximumEdm)
{
   unsigned int calls = 0;
   const ROOT::Math::GradFunctor objective(
      [&](const double *x) {
         ++calls;
         return RoundedBowl(x[0]);
      },
      1, [](const double *x, double *g) { g[0] = 2. * x[0]; });
   Minuit2Minimizer fit(kMigrad);
   fit.SetFunction(objective);
   fit.SetHessianFunction([](std::span<const double>, double *h) {
      h[0] = 2.;
      return true;
   });
   fit.SetVariable(0, "x", 5.e-4, 0.1);
   fit.SetMaxFunctionCalls(100);
   fit.SetTolerance(1.e-10);
   EXPECT_FALSE(fit.Minimize());
   EXPECT_EQ(fit.Status(), 3);
   EXPECT_EQ(fit.NCalls(), calls);
}

} // namespace
