// Synthetic models with exact minima. Print every case to make regressions visible.
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameterState.h>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Model : FCNBase {
   std::string kind;
   double unit;
   double offset;

   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      const double x = p[0] / unit;
      const double d = (x - 1.5) / 0.1;
      if (kind == "quartic")
         return offset + d * d * (1. + 0.01 * d * d);
      if (kind == "valley") {
         const double r = p[1] - x * x;
         return offset + d * d + 100. * r * r;
      }
      if (kind == "coupled") {
         const double r = (p[1] - 2.) - 3. * d;
         return offset + d * d + r * r;
      }
      // Three independent Poisson means. The exact model is a power law plus background.
      double cost = 0.;
      for (double energy : {1., 2., 4.}) {
         const double observed = 4. + 120. / (energy * energy);
         const double mean = 4. + 80. * x * std::pow(energy, -p[1]);
         if (!(mean > 0.))
            return offset + 1.e12;
         const double r = (mean - observed) / observed;
         cost += 2. * observed * (r - std::log1p(r));
      }
      return offset + cost;
   }
};

int main(int argc, char **argv)
{
   const std::string policy = argc == 2 ? argv[1] : "raw";
   if (policy != "raw" && policy != "scale10" && policy != "step")
      return 2;
   std::cout << "model strategy bounds unit start step offset x excess valid accurate calls\n";
   for (std::string kind : {"quartic", "valley", "coupled", "counts"}) {
      for (unsigned strategy : {0, 1, 2}) {
         for (std::string bounds : {"free", "lower", "box"}) {
            for (double unit : {1.e-12, 1., 1.e8, 1.e9, 1.e12}) {
               for (double start : {0.3, 2.7}) {
                  for (double step : {0.01, 0.1, 1.}) {
                     for (double offset : {0., 1.e6}) {
                        Model f;
                        f.kind = kind;
                        double scale = 1.;
                        if (policy == "scale10")
                           scale = std::pow(10., std::floor(std::log10(start * unit)));
                        if (policy == "step")
                           scale = step * unit;
                        f.unit = unit / scale;
                        f.offset = offset;
                        MnUserParameterState state;
                        state.Add("x", start * f.unit, step * f.unit);
                        if (bounds == "lower")
                           state.SetLowerLimit(0, 0.);
                        if (bounds == "box")
                           state.SetLimits(0, 0., 4. * f.unit);
                        if (kind != "quartic")
                           state.Add("y", 1., 0.1);
                        const auto m = MnMigrad(f, state, MnStrategy(strategy))(1000);
                        std::cout << kind << ' ' << strategy << ' ' << bounds << ' ' << unit << ' ' << start
                                  << ' ' << step << ' ' << offset << ' ' << m.UserState().Value(0) / f.unit << ' '
                                  << m.Fval() - offset << ' ' << m.IsValid() << ' ' << m.HasAccurateCovar()
                                  << ' ' << m.NFcn() << '\n';
                     }
                  }
               }
            }
         }
      }
   }
}
