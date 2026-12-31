#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/MnCross.h>
#include <Minuit2/MnFunctionCross.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnStrategy.h>

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

using Objective = double (*)(const std::vector<double> &);

class CountedFCN final : public FCNBase {
public:
   explicit CountedFCN(Objective objective, double up = 1.) : fObjective(objective), fUp(up) {}
   double Up() const override { return fUp; }
   double operator()(const std::vector<double> &p) const override
   {
      ++fCalls;
      return fObjective(p);
   }
   mutable unsigned int fCalls = 0;

private:
   Objective fObjective;
   double fUp;
};

void PrintCross(const char *label, const MnCross &cross, unsigned int evaluations)
{
   std::cout << label << " valid=" << cross.IsValid() << " at_limit=" << cross.AtLimit()
             << " at_max_fcn=" << cross.AtMaxFcn() << " new_minimum=" << cross.NewMinimum()
             << " reported=" << cross.NFcn() << " observed=" << evaluations << " value=" << cross.Value()
             << " retained_x=" << cross.State().Value(0) << '\n';
}

struct CrossingCase {
   const char *label;
   Objective fcn;
   double up;
   bool nuisance;
   unsigned int budget;
};

MnCross RunCross(const CrossingCase &test)
{
   MnUserParameterState state;
   state.Add("x", 0., 0.1);
   if (test.nuisance)
      state.Add("y", 0.3, 0.1);
   state.Fix(0);
   CountedFCN fcn(test.fcn, test.up);
   const MnStrategy strategy(1);
   const MnFunctionCross cross(fcn, state, 0., strategy);
   const unsigned int parameter[] = {0};
   const double start[] = {0.};
   const double direction[] = {1.};
   auto result = cross(parameter, start, direction, 0.1, test.budget);
   PrintCross(test.label, result, fcn.fCalls);
   return result;
}

#ifdef CHECK_CROSS_STATUS
void Require(MnCross::Status observed, MnCross::Status expected)
{
   if (observed != expected) {
      std::cerr << "unexpected status " << static_cast<int>(observed) << ", expected " << static_cast<int>(expected)
                << '\n';
      std::exit(1);
   }
}
#endif

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::hexfloat;

   // All three sampled points are above Up and the third is farther from Up.
   const auto noBracket = RunCross({"no-bracket", [](const auto &p) { return 2. + std::pow(p[0] + 0.5, 2); },
                                    1., false, 1000});
   // The points bracket the target but the parabola's discriminant is below machine precision.
   const auto noInterpolation = RunCross(
      {"interpolation", [](const auto &p) { return 1e-10 * (0.25 + p[0] + p[0] * p[0]); }, 1e-10, false, 1000});
   const auto failedMinimization = RunCross(
      {"invalid-minimum", [](const auto &) { return std::numeric_limits<double>::quiet_NaN(); }, 1., true, 1000});
   const auto betterMinimum = RunCross({"better-minimum", [](const auto &) { return -1.; }, 1., false, 1000});
   const auto callLimit = RunCross(
      {"call-limit", [](const auto &p) { return p[0] * p[0] + p[1] * p[1]; }, 1., true, 1});

   CountedFCN fcn([](const auto &p) {
      const double x2 = p[0] * p[0];
      return (p[0] <= 0. ? x2 : 0.5 * (1. - std::exp(-2. * x2))) + p[1] * p[1];
   });
   MnUserParameterState state;
   state.Add("x", 0., 0.1);
   state.Add("y", 0., 0.1);
   const auto minimum = MnMigrad(fcn, state)();
   if (!minimum.IsValid())
      return 1;
   const MnMinos minos(fcn, minimum);
   fcn.fCalls = 0;
   const auto error = minos.Minos(0);
   std::cout << "MINOS lower=" << error.Lower() << " upper=" << error.Upper()
             << " lower_valid=" << error.LowerValid() << " upper_valid=" << error.UpperValid()
             << " reported=" << error.NFcn() << " observed=" << fcn.fCalls << '\n';
   fcn.fCalls = 0;
   const auto upper = minos.Upval(0);
   PrintCross("iterations", upper, fcn.fCalls);
   fcn.fCalls = 0;
   const auto lower = minos.Loval(0);
   PrintCross("crossed", lower, fcn.fCalls);

#ifdef CHECK_CROSS_STATUS
   using Status = MnCross::Status;
   Require(noBracket.GetStatus(), Status::NoBracket);
   Require(noInterpolation.GetStatus(), Status::InterpolationFailed);
   Require(failedMinimization.GetStatus(), Status::MinimizationFailed);
   Require(betterMinimum.GetStatus(), Status::NewMinimum);
   Require(callLimit.GetStatus(), Status::CallLimit);
   Require(upper.GetStatus(), Status::IterationLimit);
   Require(lower.GetStatus(), Status::Converged);
   Require(error.UpperStatus(), upper.GetStatus());
   Require(error.LowerStatus(), lower.GetStatus());
   if (error.UpperNFcn() != upper.NFcn() || error.LowerNFcn() != lower.NFcn())
      return 1;
#endif
}
