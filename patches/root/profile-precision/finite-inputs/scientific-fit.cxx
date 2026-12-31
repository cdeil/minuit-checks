#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <string_view>

using namespace ROOT::Minuit2;

namespace {

// Gaussian measurements of a straight-line calibration curve, with standard uncertainty 1.
// floatObjective models an external fitting backend that returns the objective in binary32.
struct Calibration final : FCNBase {
   static constexpr std::array<double, 6> time{1.25, 2.25, 3.25, 4.25, 5.25, 6.25};
   static constexpr std::array<double, 6> reading{24.9375, 17.6875, 24.4375, 9.1875, 9.9375, 20.6875};
   bool floatObjective = true;
   mutable unsigned calls = 0;
   mutable unsigned nonfinite = 0;

   double operator()(const std::vector<double> &parameter) const override
   {
      ++calls;
      nonfinite += !std::isfinite(parameter[0]) || !std::isfinite(parameter[1]);
      const double value = Chisquare(parameter[0], parameter[1]);
      return floatObjective ? static_cast<float>(value) : value;
   }

   static double Chisquare(double intercept, double slope)
   {
      double total = 0.;
      for (unsigned i = 0; i < time.size(); ++i) {
         const double residual = reading[i] - (intercept + slope * time[i]);
         total += residual * residual;
      }
      return total;
   }

   double Up() const override { return 1.; }
};

struct ExactFit {
   double intercept;
   double slope;
   double interceptError;
   double slopeError;
};

ExactFit NormalEquations()
{
   double timeMean = 0.;
   double readingMean = 0.;
   for (unsigned i = 0; i < Calibration::time.size(); ++i) {
      timeMean += Calibration::time[i] / Calibration::time.size();
      readingMean += Calibration::reading[i] / Calibration::reading.size();
   }
   double timeSumSquares = 0.;
   double crossProduct = 0.;
   for (unsigned i = 0; i < Calibration::time.size(); ++i) {
      const double t = Calibration::time[i] - timeMean;
      timeSumSquares += t * t;
      crossProduct += t * (Calibration::reading[i] - readingMean);
   }
   const double slope = crossProduct / timeSumSquares;
   const double slopeError = 1. / std::sqrt(timeSumSquares);
   const double interceptError = std::sqrt(1. / Calibration::time.size() + timeMean * timeMean / timeSumSquares);
   return {readingMean - slope * timeMean, slope, interceptError, slopeError};
}

bool Check(bool rounded, bool guarded, const ExactFit &exact)
{
   Calibration fcn;
   fcn.floatObjective = rounded;
   MnUserParameterState state;
   state.Add("intercept", 23.841785714285717, 1.);
   state.Add("slope", -1.8846428571428571, .25);
   const auto minimum = MnMigrad(fcn, state, MnStrategy(0))(150, .1);
   const auto &fit = minimum.UserState();
   std::cout << (rounded ? "binary32" : "binary64") << " parent valid=" << minimum.IsValid()
             << " calls=" << fcn.calls << " nonfinite=" << fcn.nonfinite << " fval=" << minimum.Fval()
             << " intercept=" << fit.Value(0) << " slope=" << fit.Value(1)
             << " errors=" << fit.Error(0) << ',' << fit.Error(1) << '\n';
   bool pass = minimum.IsValid() && fcn.calls == 22 && fcn.nonfinite == 0 && std::isfinite(fit.Error(0)) &&
               std::isfinite(fit.Error(1)) && std::abs(fit.Value(0) - exact.intercept) < .001 &&
               std::abs(fit.Value(1) - exact.slope) < .001;
   if (!pass)
      return false;

   const auto minos = MnMinos(fcn, minimum, 0);
   for (unsigned parameter = 0; parameter < 2; ++parameter) {
      fcn.calls = fcn.nonfinite = 0;
      const auto profile = minos.Minos(parameter, 150, .1);
      const bool badUpper = rounded && parameter == 1;
      const unsigned expectedCalls = badUpper ? (guarded ? 31 : 46) : 30;
      const unsigned expectedNonfinite = badUpper && !guarded ? 15 : 0;
      const double exactError = parameter == 0 ? exact.interceptError : exact.slopeError;
      const double lowerLevel = std::pow((fit.Value(parameter) + profile.Lower() -
                                          (parameter == 0 ? exact.intercept : exact.slope)) / exactError, 2);
      const double upperLevel = std::pow((fit.Value(parameter) + profile.Upper() -
                                          (parameter == 0 ? exact.intercept : exact.slope)) / exactError, 2);
      std::cout << (parameter == 0 ? "intercept" : "slope") << " MINOS lower/upper valid=" << profile.LowerValid()
                << profile.UpperValid() << " calls=" << fcn.calls << " reported=" << profile.NFcn()
                << " nonfinite=" << fcn.nonfinite << " offsets=" << profile.Lower() << ',' << profile.Upper()
                << " exact levels=" << lowerLevel << ',' << upperLevel << '\n';
      pass &= profile.LowerValid() && profile.UpperValid() == !badUpper && (!rounded || fcn.calls == expectedCalls) &&
              fcn.calls == profile.NFcn() && fcn.nonfinite == expectedNonfinite &&
              std::abs(lowerLevel - 1.) < (rounded ? .001 : 1.e-7);
      if (!badUpper)
         pass &= std::abs(upperLevel - 1.) < (rounded ? .001 : 1.e-7);
   }

   fcn.calls = fcn.nonfinite = 0;
   const auto contour = MnContours(fcn, minimum, 0).Contour(0, 1, 12);
   const auto &points = contour();
   const double exactMinimum = Calibration::Chisquare(exact.intercept, exact.slope);
   double maxLevelError = 0.;
   for (const auto &[intercept, slope] : points) {
      const double level = Calibration::Chisquare(intercept, slope) - exactMinimum;
      maxLevelError = std::max(maxLevelError, std::abs(level - 1.));
   }
   std::cout << "contour points=" << points.size() << " calls=" << fcn.calls << " reported=" << contour.NFcn()
             << " nonfinite=" << fcn.nonfinite << " max exact level error=" << maxLevelError << '\n';
   if (rounded)
      pass &= points.empty() && fcn.calls == (guarded ? 61 : 76) && fcn.nonfinite == (guarded ? 0 : 15);
   else
      pass &= points.size() == 12 && fcn.nonfinite == 0 && maxLevelError < .01;
   return pass && fcn.calls == contour.NFcn();
}

} // namespace

int main(int argc, char **argv)
{
   if (argc != 2 || (std::string_view(argv[1]) != "base" && std::string_view(argv[1]) != "guarded"))
      return EXIT_FAILURE;
   const bool guarded = std::string_view(argv[1]) == "guarded";
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   const auto exact = NormalEquations();
   std::cout << "exact intercept=" << exact.intercept << " slope=" << exact.slope
             << " errors=" << exact.interceptError << ',' << exact.slopeError << '\n';
   const bool binary32 = Check(true, guarded, exact);
   const bool binary64 = Check(false, guarded, exact);
   return binary32 && binary64 ? EXIT_SUCCESS : EXIT_FAILURE;
}
