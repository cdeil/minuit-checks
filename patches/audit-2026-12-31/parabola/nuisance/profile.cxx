#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

namespace {
std::array<unsigned, 2> hits{};
}

// Called only at the return added by the patch in the traced executable.
extern "C" void MinosLinearProfileHit(bool upper)
{
   ++hits[upper];
}

namespace {
class CalibrationLoss : public FCNBase {
public:
   CalibrationLoss(double left, double right, double weight, double level, bool bounded)
      : fLeft(left), fRight(right), fWeight(weight), fUp(level), fBounded(bounded)
   {
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const double residual = p[0] - p[1];
      const double width = residual < 0 ? fLeft : fRight;
      const double absolute = std::abs(residual);
      const double loss = absolute <= width ? residual * residual : width * (2 * absolute - width);
      return loss + fWeight * p[1] * p[1];
   }

   double Up() const override { return fUp; }
   bool HasGradient() const override { return true; }
   bool HasHessian() const override { return true; }

   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const double derivative = 2 * std::clamp(p[0] - p[1], -fLeft, fRight);
      return {derivative, 2 * fWeight * p[1] - derivative};
   }

   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      const double residual = p[0] - p[1];
      const double curvature = -fLeft <= residual && residual <= fRight ? 2 : 0;
      return {curvature, -curvature, -curvature, curvature + 2 * fWeight};
   }

   long double UnboundedNuisance(long double x) const
   {
      const long double weight = fWeight;
      return std::clamp(x / (1 + weight), -fLeft / weight, fRight / weight);
   }

   long double Nuisance(long double x) const
   {
      const auto nuisance = UnboundedNuisance(x);
      return fBounded ? std::clamp(nuisance, -0.125L, 0.1875L) : nuisance;
   }

   long double ReferenceLoss(long double x, long double z) const
   {
      const long double residual = std::abs(x - z);
      const long double width = x < z ? fLeft : fRight;
      // Subtract the excess squared from the local parabola.
      const long double excess = std::max(0.L, residual - width);
      return (residual + excess) * (residual - excess) + fWeight * z * z;
   }

   long double Profile(long double x) const { return ReferenceLoss(x, Nuisance(x)); }

   long double ReferenceEnd(int side) const
   {
      const long double weight = fWeight;
      const long double curvature = weight / (1 + weight);
      const long double width = side < 0 ? fLeft : fRight;
      if (!fBounded) {
         const long double transition = width * width / curvature;
         return side * (fUp <= transition ? std::sqrt(fUp / curvature) : (fUp + transition) / (2 * width));
      }
      long double low = 0;
      long double high = 1;
      while (Profile(side * high) < fUp)
         high *= 2;
      for (int step = 0; step < 64; ++step) {
         const long double mid = (low + high) / 2;
         if (Profile(side * mid) < fUp)
            low = mid;
         else
            high = mid;
      }
      return side * (low + high) / 2;
   }

   mutable unsigned calls = 0;

private:
   double fLeft, fRight, fWeight, fUp;
   bool fBounded;
};

void Run(unsigned id, double left, double right, double weight, double level, bool bounded, bool displaced)
{
   const CalibrationLoss loss(left, right, weight, level, bounded);
   MnUserParameterState state;
   state.Add("signal", displaced ? 0.09375 : 0., 0.25);
   if (bounded)
      state.Add("calibration", displaced ? -0.0625 : 0., 0.125, -0.125, 0.1875);
   else
      state.Add("calibration", displaced ? -0.0625 : 0., 0.125);

   const auto minimum = MnMigrad(loss, state)(0, 0.0001);
   if (!minimum.IsValid()) {
      std::cout << id << "\tinvalid-minimum\n";
      return;
   }
   const unsigned fitCalls = loss.calls;
   hits = {};
   const auto interval = MnMinos(loss, minimum).Minos(0, 0, 0.0001);
   for (int side : {-1, 1}) {
      const bool upper = side > 0;
      const auto &profileState = upper ? interval.UpperState() : interval.LowerState();
      const long double endpoint = interval.Min() + (upper ? interval.Upper() : interval.Lower());
      const long double target = loss.ReferenceEnd(side);
      const double fixed = profileState.Value(0);
      const double nuisance = profileState.Value(1);
      const auto levelError = std::abs(loss.Profile(endpoint) / loss.Up() - 1);
      const auto endError = std::abs((endpoint - target) / target);
      const auto conditionalGap = (loss.ReferenceLoss(fixed, nuisance) - loss.Profile(fixed)) / loss.Up();
      const bool activeBound = loss.Nuisance(target) != loss.UnboundedNuisance(target);
      std::cout << id << '\t' << side << '\t' << left << '\t' << right << '\t' << weight << '\t' << level << '\t'
                << bounded << '\t' << displaced << '\t' << hits[upper] << '\t' << interval.IsValid() << '\t'
                << (upper ? interval.UpperValid() : interval.LowerValid()) << '\t'
                << (upper ? interval.AtUpperLimit() : interval.AtLowerLimit()) << '\t'
                << (upper ? interval.AtUpperMaxFcn() : interval.AtLowerMaxFcn()) << '\t'
                << (upper ? interval.UpperNewMin() : interval.LowerNewMin()) << '\t'
                << minimum.UserState().Value(0) << '\t' << minimum.UserState().Value(1) << '\t' << minimum.Fval()
                << '\t' << endpoint << '\t'
                << target << '\t' << levelError << '\t' << endError << '\t' << fixed << '\t' << nuisance << '\t'
                << loss.Nuisance(fixed) << '\t' << conditionalGap << '\t' << activeBound << '\t' << interval.NFcn() << '\t'
                << (loss.calls - fitCalls) << '\n';
   }
}
} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   std::cout << "id\tside\tleft\tright\tweight\tup\tbounded\tdisplaced\thit\tinterval\tvalid\tat_limit\tat_max\tnew_min"
                "\tfit_x\tfit_z\tfit_fcn\tendpoint\ttarget\tlevel_error\tend_error\tstate_x\tstate_z\ttarget_z"
                "\tconditional_gap\tactive_bound\tminos_calls\tactual_calls\n";
   constexpr std::array widths{0.03125, 0.0625, 0.125, 0.1875, 0.25, 0.375, 0.5, 0.75, 1.};
   unsigned id = 0;
   for (bool bounded : {false, true})
      for (bool displaced : {false, true})
         for (double weight : {0.25, 0.5, 1., 2., 4.})
            for (double level : {0.125, 0.25, 0.5, 1., 2.})
               for (double left : widths)
                  for (double right : widths)
                     Run(++id, left, right, weight, level, bounded, displaced);
}
