#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>

namespace {

using namespace ROOT::Minuit2;

class Huber : public FCNBase {
public:
   enum class Evaluation { Binary64, Binary32, Quarter };

   Huber(double offset, Evaluation evaluation) : fOffset(offset), fEvaluation(evaluation) {}

   static constexpr double Width = 9. / 64.;
   static constexpr double Crossing = (1. + Width * Width) / (2. * Width);

   double Level(double x) const
   {
      x = std::abs(x);
      return x <= Width ? x * x : 2. * Width * x - Width * Width;
   }

   double operator()(const std::vector<double> &p) const override
   {
      const double level = Level(p[0]);
      switch (fEvaluation) {
      case Evaluation::Binary32:
         return static_cast<float>(fOffset + level);
      case Evaluation::Quarter:
         return fOffset + std::nearbyint(4. * level) / 4.;
      case Evaluation::Binary64:
         return fOffset + level;
      }
      return std::numeric_limits<double>::quiet_NaN();
   }

   double Up() const override { return 1.; }
   bool HasGradient() const override { return true; }
   bool HasHessian() const override { return true; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      return {2. * std::clamp(p[0], -Width, Width)};
   }
   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      return {std::abs(p[0]) <= Width ? 2. : 0.};
   }

private:
   double fOffset;
   Evaluation fEvaluation;
};

class ShallowProfile : public FCNBase {
public:
   explicit ShallowProfile(double offset) : fOffset(offset) {}

   static constexpr double Crossing = 1.75;
   static constexpr double Delta = 0x1p-15;

   double Level(double x) const { return Evaluate(x).level; }
   double operator()(const std::vector<double> &p) const override { return fOffset + Level(p[0]); }
   double Up() const override { return 1.; }
   bool HasGradient() const override { return true; }
   bool HasHessian() const override { return true; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      return {std::copysign(Evaluate(p[0]).slope, p[0])};
   }
   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      return {Evaluate(p[0]).curvature};
   }

private:
   struct ProfileValue {
      double level;
      double slope;
      double curvature;
   };

   static ProfileValue Evaluate(double x)
   {
      x = std::abs(x);
      if (x <= 0.5) {
         // With u = 4*x*x, the core is x*x*S(u). It has curvature 8 at zero
         // and matches the value, slope and curvature of the line at x = 0.5.
         const double u = 4. * x * x;
         const double v = 1. - u;
         const double s = 1. + (13. * v - 1.) * v * v / 4.;
         const double ds = (2. * v - 39. * v * v) / 4.;
         const double dds = (78. * v - 2.) / 4.;
         return {x * x * s, 2. * x * (s + u * ds), 2. * (s + u * ds) + 4. * u * (2. * ds + u * dds)};
      }
      if (x <= 1.)
         return {x - 0.25, 1., 0.};
      if (x < 1.25) {
         // Match two lines in value, slope and curvature with a quintic.
         const double t = 4. * (x - 1.);
         const double a = 1. - 12. * Delta;
         const double b = -1.75 + 18.5 * Delta;
         const double c = 0.75 - 7.5 * Delta;
         return {0.75 + t * (0.25 + t * t * (a + t * (b + t * c))),
                 4. * (0.25 + t * t * (3. * a + t * (4. * b + t * 5. * c))),
                 16. * t * (6. * a + t * (12. * b + t * 20. * c))};
      }
      return {1. + 2. * Delta * (x - Crossing), 2. * Delta, 0.};
   }

   double fOffset;
};

template <typename Profile>
void Test(const char *label, const Profile &fcn, double precision = 0.)
{
   MnUserParameterState state;
   state.Add("x", 0., 0.25);
   if (precision > 0.)
      state.SetPrecision(precision);

   const auto minimum = MnMigrad(fcn, state)(0, 0.01);
   std::cout << label << '\t' << minimum.IsValid();
   if (!minimum.IsValid()) {
      std::cout << '\n';
      return;
   }

   const auto result = MnMinos(fcn, minimum).Minos(0, 0, 0.01);
   const double missing = std::numeric_limits<double>::quiet_NaN();
   const double lower = result.LowerValid() ? result.Lower() : missing;
   const double upper = result.UpperValid() ? result.Upper() : missing;
   std::cout << '\t' << result.LowerValid() << '\t' << lower << '\t'
             << result.UpperValid() << '\t' << upper << '\t' << Profile::Crossing << '\t'
             << fcn.Level(upper) << '\t' << fcn({upper}) - minimum.Fval() << '\t' << result.NFcn() << '\n';
}

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   std::cout << "case\tfit_valid\tlower_valid\tlower\tupper_valid\tupper\ttrue_upper\ttrue_level\tFCN_increment\tcalls\n";

   const Huber largeOffset(0x1p50, Huber::Evaluation::Binary64);
   Test("huber-binary64-default", largeOffset);
   Test("huber-binary64-understated", largeOffset, 0x1p-60);
   const Huber floatOffset(0x1p21, Huber::Evaluation::Binary32);
   Test("huber-binary32-default", floatOffset);
   Test("huber-binary32-declared", floatOffset, std::numeric_limits<float>::epsilon());
   Test("huber-quarter-centered", Huber(0., Huber::Evaluation::Quarter), 1. / 8.);
   Test("huber-quarter-shifted", Huber(-1., Huber::Evaluation::Quarter), 1. / 8.);
   Test("shallow-centered", ShallowProfile(0.));
   Test("shallow-shifted", ShallowProfile(0x1p39));
}
