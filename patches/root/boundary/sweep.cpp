#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"

#include "probe.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>

using namespace ROOT::Minuit2;

struct Curve : FCNBase {
   double goal, sigma, slope, shift, sign;
   bool analytic, box, curved;
   mutable int calls = 0;
   double Up() const override { return 1.; }
   bool HasGradient() const override { return analytic; }
   double cost(double x, double y) const
   {
      const auto z = (x - goal) / sigma;
      const auto r = y - slope * (curved ? std::asinh(z) : z);
      return z * z + r * r;
   }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const double x = p[1] * sign;
      if (!(x >= 0. && (!box || x <= 1.) && std::isfinite(x) && std::isfinite(p[2]) && p[0] == 42.))
         throw std::domain_error("infeasible");
      return cost(x, p[2]) - shift;
   }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const auto z = (sign * p[1] - goal) / sigma;
      const auto r = p[2] - slope * (curved ? std::asinh(z) : z);
      const auto derivative = curved ? slope / std::hypot(1., z) : slope;
      return {0., sign * 2 * (z - derivative * r) / sigma, 2 * r};
   }
};

int main(int argc, char **argv)
{
   const bool curved = argc > 2 && std::string(argv[2]) == "--curved";
   const bool verify = curved || (argc > 2 && std::string(argv[2]) == "--verify");
   checks::ProbeReport report;
   std::mt19937_64 rng(argc > 1 ? std::stoul(argv[1]) : 24709);
   auto draw = [&]() { return std::ldexp(static_cast<double>(rng() >> 11), -53); };
   for (int i = 0; i < 25000; ++i) {
      Curve c;
      c.curved = curved;
      c.box = draw() < .5;
      c.sign = draw() < .5 ? 1. : -1.;
      c.analytic = draw() < .5;
      c.sigma = std::pow(10., -4. + 3. * draw());
      c.slope = 4. * draw() - 2.;
      const double step = c.sigma * std::pow(10., 4. * draw() - 2.);
      const double y = 2. * draw() - 1.;
      const double d = c.sigma * std::pow(10., 2. * draw() - 1.);
      const unsigned strategy = i % 3;
      for (int j = 0; j < 4; ++j) {
         const double start = j == 3 ? 0. : draw();
         c.goal = j == 0 ? -d : j == 1 ? 0. : d;
         c.shift = i % 2 ? c.cost(start, y) : 0.;
         MnUserParameterState p;
         p.Add("fixed", 42., 0.1);
         p.Fix(0);
         p.Add("x", start * c.sign, step);
         if (c.box)
            p.SetLimits(1, std::min(0., c.sign), std::max(0., c.sign));
         else if (c.sign < 0.)
            p.SetUpperLimit(1, 0.);
         else
            p.SetLowerLimit(1, 0.);
         p.Add("y", y, 1.);
         c.calls = 0;
         bool valid = false, consistent = false, domain = true;
         double excess = std::numeric_limits<double>::quiet_NaN();
         try {
            const auto m = MnMigrad(c, p, MnStrategy{strategy})(1000);
            const auto &s = m.UserState();
            excess = c.cost(s.Value(1) * c.sign, s.Value(2)) - std::pow(std::min(0., c.goal / c.sigma), 2);
            valid = m.IsValid();
            consistent = c.calls == m.NFcn();
            if (verify && valid) {
               auto cost = [&](double x) { return c.cost(x, s.Value(2)) - c.shift; };
               const double width = c.box ? 1. : std::numeric_limits<double>::infinity();
               report.check(cost, s.Value(1) * c.sign, step, width, m.Fval(), excess);
            }
         } catch (const std::domain_error &) {
            domain = false;
         }
         if (verify)
            continue;
         std::printf("%d %d %d %d %d %d %d %d %d %.14g %d\n", i, j, c.box, c.analytic, strategy,
                     valid && excess >= -1.e-7 && excess <= .01, valid, domain, consistent, excess, c.calls);
      }
   }
   if (verify)
      report.print();
}
