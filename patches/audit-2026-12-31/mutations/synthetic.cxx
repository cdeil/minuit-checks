#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"

#include "gtest/gtest.h"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <sstream>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

class ConvexFit : public FCNBase {
public:
   explicit ConvexFit(bool withGradient) : fWithGradient(withGradient) {}

   static double Center(unsigned int i) { return 0.15 * (static_cast<int>(i % 7) - 3); }
   static double Scale(unsigned int i)
   {
      // Spread the curvatures by more than two orders of magnitude.
      return 0.05 + 0.6 * (i % 4);
   }

   double Up() const override { return 1.7; }
   bool HasGradient() const override { return fWithGradient; }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return Evaluate(p);
   }

   static double Evaluate(const std::vector<double> &p)
   {
      double f = 3.;
      double previous = 0.;
      for (unsigned int i = 0; i < p.size(); ++i) {
         const double r = (p[i] - Center(i)) / Scale(i);
         const double warped = r * (1. + 0.12 * r * r);
         const double coupling = r - 0.3 * previous;
         f += warped * warped + 0.4 * coupling * coupling;
         previous = r;
      }
      return f;
   }

   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      std::vector<double> gradient(p.size());
      double previous = 0.;
      for (unsigned int i = 0; i < p.size(); ++i) {
         const double scale = Scale(i);
         const double r = (p[i] - Center(i)) / scale;
         const double warped = r * (1. + 0.12 * r * r);
         const double coupling = r - 0.3 * previous;
         gradient[i] += (2. * warped * (1. + 0.36 * r * r) + 0.8 * coupling) / scale;
         if (i > 0)
            gradient[i - 1] -= 0.24 * coupling / Scale(i - 1);
         previous = r;
      }
      return gradient;
   }

   mutable unsigned int calls = 0;

private:
   bool fWithGradient;
};

TEST(MutationSynthetic, ConvexOneToOneHundredDimensions)
{
   for (unsigned int n : {1u, 2u, 5u, 12u, 30u, 100u}) {
      for (int seed : {0, 1, 2, 3}) {
         for (bool analytical : {false, true}) {
            const std::string name = "n" + std::to_string(n) + "_s" + std::to_string(seed) +
                                     (analytical ? "_analytic" : "_numeric");
            SCOPED_TRACE(name);
            const ConvexFit fcn(analytical);
            MnUserParameters p;
            for (unsigned int i = 0; i < n; ++i) {
               const int direction = (i + seed) % 2 ? -1 : 1;
               const double span = 0.3 + 0.4 * ((i + 2 * seed + seed / 2) % 6);
               const double scale = ConvexFit::Scale(i);
               p.Add("p" + std::to_string(i), ConvexFit::Center(i) + direction * span * scale, 0.6 * scale);
            }

            const auto min = MnMigrad(fcn, p, MnStrategy(seed % 2))(30000, 0.01);
            const auto values = min.UserState().Params();
            const double trueGap = ConvexFit::Evaluate(values) - 3.;
            double maxResidual = 0.;
            for (unsigned int i = 0; i < n; ++i)
               maxResidual = std::max(maxResidual, std::abs(values[i] - ConvexFit::Center(i)) / ConvexFit::Scale(i));
            std::ostringstream data;
            data << std::setprecision(17) << min.IsValid() << " " << trueGap << " " << maxResidual << " "
                 << min.Edm() << " " << min.NFcn() << " " << fcn.calls;
            RecordProperty(name, data.str());

            // Each term is nonnegative and all terms vanish at the known center.
            EXPECT_TRUE(min.IsValid());
            EXPECT_LT(trueGap, 3.e-4);
            EXPECT_LT(maxResidual, 0.015);
            EXPECT_NEAR(min.Fval(), trueGap + 3., 1.e-10);
            EXPECT_EQ(min.NFcn(), fcn.calls);
         }
      }
   }
}

} // namespace
