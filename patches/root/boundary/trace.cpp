// Observe the angle immediately before ROOT calls the physical model.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"

#include <cmath>
#include <cstdio>
#include <limits>
#include <stdexcept>

namespace ROOT::Minuit2 {
static double angle;

void RecordAngle(double u)
{
   angle = u;
}
} // namespace ROOT::Minuit2

using namespace ROOT::Minuit2;

struct Offset : FCNBase {
   bool shifted;
   mutable int calls = 0;
   double operator()(const std::vector<double> &p) const override
   {
      const double x = p[0];
      if (!std::isfinite(angle) || std::abs(3 * std::sin(angle) - x) > 2.e-15)
         throw std::runtime_error("inconsistent angle");
      const double z = x - 1.5;
      const double value = (z * z - (shifted ? 16. : 0.)) / (2 * 0.1 * 0.1);
      std::printf("%s[%.17g,%.17g,%.17g]", calls++ ? "," : "", angle, x, value);
      angle = std::numeric_limits<double>::quiet_NaN();
      return value;
   }
   double Up() const override { return 0.5; }
};

int main()
{
   for (bool shifted : {false, true}) {
      Offset f;
      f.shifted = shifted;
      angle = std::numeric_limits<double>::quiet_NaN();
      MnUserParameters p;
      p.Add("x", -2.5, 0.6, -3., 3.);
      std::printf("%s{\"points\":[", shifted ? "," : "[");
      const auto m = MnMigrad(f, p)();
      if (f.calls != m.NFcn() || !m.IsValid())
         throw std::runtime_error("unexpected status or count");
      std::printf("],\"x\":%.17g,\"error\":%.17g,\"edm\":%.17g}", m.UserState().Value(0),
                  m.UserState().Error(0), m.Edm());
   }
   std::puts("]");
}
