#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string_view>
#include <vector>

using namespace ROOT::Minuit2;

namespace {
constexpr double infinity = std::numeric_limits<double>::infinity();
constexpr double coupling = 0.125;

class BoundedHuber final : public FCNBase {
public:
   BoundedHuber(double low, double high, bool nuisance, double tilt, bool analytic)
      : fLow(low), fHigh(high), fNuisance(nuisance), fTilt(tilt), fAnalytic(analytic)
   {
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const double x = p[0];
      if (!std::isfinite(x))
         ++nonfinite;
      else if (x < fLow || x > fHigh)
         ++outside;

      const double r = std::abs(x);
      const double huber = r <= 0.25 ? 4. * r * r : 2. * r - 0.25;
      const double residual = fNuisance ? p[1] - coupling * x : 0.;
      return huber + residual * residual + fTilt * x;
   }

   double Up() const override { return 1.; }
   bool HasGradient() const override { return fAnalytic; }
   bool HasHessian() const override { return fAnalytic; }

   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const double r = std::abs(p[0]);
      const double slope = std::copysign(std::min(8. * r, 2.), p[0]) + fTilt;
      if (!fNuisance)
         return {slope};
      const double dy = 2. * (p[1] - coupling * p[0]);
      return {slope - coupling * dy, dy};
   }

   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      const double curvature = std::abs(p[0]) <= 0.25 ? 8. : 0.;
      if (!fNuisance)
         return {curvature};
      return {curvature + 2. * coupling * coupling, -2. * coupling, -2. * coupling, 2.};
   }

   mutable unsigned calls = 0;
   mutable unsigned nonfinite = 0;
   mutable unsigned outside = 0;

private:
   double fLow;
   double fHigh;
   bool fNuisance;
   double fTilt;
   bool fAnalytic;
};

bool Scan(double low, double high, bool nuisance, unsigned budget, double tilt = 0., bool analytic = true)
{
   BoundedHuber fcn(low, high, nuisance, tilt, analytic);
   MnUserParameterState state;
   state.Add("x", 0., 0.25);
   if (std::isfinite(low) && std::isfinite(high))
      state.SetLimits(0, low, high);
   else if (std::isfinite(low))
      state.SetLowerLimit(0, low);
   else
      state.SetUpperLimit(0, high);
   if (nuisance)
      state.Add("y", 0., 0.5);

   const auto minimum = MnMigrad(fcn, state)(0, 0.01);
   if (!minimum.IsValid()) {
      std::cerr << "MIGRAD failed for [" << low << ", " << high << "]\n";
      return false;
   }

   const MnMinos minos(fcn, minimum);
   const double center = minimum.UserState().Value(0);
   for (int direction : {1, -1}) {
      fcn.calls = fcn.nonfinite = fcn.outside = 0;
      const auto cross = direction == 1 ? minos.Upval(0, budget, 0.01) : minos.Loval(0, budget, 0.01);
      const MinosError error(0, center, direction == -1 ? cross : MnCross{}, direction == 1 ? cross : MnCross{});
      const double endpoint = center + (direction == 1 ? error.Upper() : error.Lower());
      const double reference = direction == 1 ? std::min(high, 1.25 / (2. + tilt))
                                             : std::max(low, -1.25 / (2. - tilt));
      std::cout << low << '\t' << high << '\t' << nuisance << '\t' << tilt << '\t' << analytic << '\t' << budget << '\t'
                << direction << '\t' << cross.IsValid() << '\t' << cross.AtLimit() << '\t' << cross.AtMaxFcn() << '\t'
                << endpoint << '\t' << reference << '\t' << cross.NFcn() << '\t' << fcn.calls << '\t'
                << fcn.nonfinite << '\t' << fcn.outside << '\n';
   }
   return true;
}
}

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   std::cout << "low\thigh\tnuisance\ttilt\tanalytic\tmaxcalls\tdirection\tvalid\tat_limit\tat_maxfcn\tendpoint\treference"
                "\treported_calls\tobserved_calls\tnonfinite_x\tout_of_bounds_x\n";

   if (argc == 2 && std::string_view(argv[1]) == "--grid") {
      for (bool nuisance : {false, true}) {
         for (int i = 0; i <= 1000; ++i) {
            const double high = 0.6 + i / 10000.;
            for (double low : {-infinity, -0.75, -high}) {
               if (!Scan(low, high, nuisance, 0))
                  return 1;
            }
         }
      }
      return 0;
   }

   if (!Scan(-infinity, 0.65, false, 0) || !Scan(-0.75, 0.6, false, 0) || !Scan(-0.75, 0.626, false, 0) ||
       !Scan(-0.625, 0.625, false, 0) || !Scan(0., 1., true, 0, 0.25))
      return 1;
   for (bool nuisance : {false, true}) {
      for (unsigned budget : {0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11}) {
         if (!Scan(-1., 1., nuisance, budget))
            return 1;
      }
   }
   for (unsigned budget : {0, 25, 33, 40, 41}) {
      if (!Scan(-infinity, 0.6002, true, budget, 0., false))
         return 1;
   }
}
