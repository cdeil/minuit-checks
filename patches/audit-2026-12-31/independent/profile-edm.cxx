#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Chain : FCNBase {
   struct Parameter {
      double weight;
      double center;
      double coupling;
      double start;
      double step;
   };

   std::vector<Parameter> params;
   double offset = 0.;
   double noise = 0.;
   mutable unsigned calls = 0;

   double Up() const override { return 1.; }
   double Value(const std::vector<double> &p, double sum) const
   {
      for (unsigned i = 0; i < p.size(); ++i) {
         const double d = p[i] - params[i].center;
         sum += params[i].weight * d * d;
         sum += double(0.1f) * params[i].weight * d * d * d * d;
         if (i + 1 < p.size())
            sum += params[i].coupling * d * (p[i + 1] - params[i + 1].center);
      }
      return sum;
   }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      std::uint64_t hash = 1469598103934665603ull;
      for (double x : p) {
         std::uint64_t bits;
         std::memcpy(&bits, &x, sizeof bits);
         hash = (hash ^ bits) * 1099511628211ull;
         hash ^= hash >> 29;
      }
      const double u = 2. * double(hash >> 11) / 9007199254740992. - 1.;
      return Value(p, offset) * (1. + noise * u);
   }

   // The reference Hessian is strictly diagonally dominant with positive diagonal.
   // Exact one-dimensional minimization of each nuisance coordinate converges to the unique profile minimum.
   double Profile(std::vector<double> p, unsigned fixed) const
   {
      for (unsigned sweep = 0; sweep < 35; ++sweep) {
         for (unsigned i = fixed; i < p.size(); ++i) {
            double coupling = i ? params[i - 1].coupling * (p[i - 1] - params[i - 1].center) : 0.;
            if (i + 1 < p.size())
               coupling += params[i].coupling * (p[i + 1] - params[i + 1].center);
            double d = 0.;
            for (unsigned j = 0; j < 12; ++j) {
               const double g = params[i].weight * (2 * d + 4 * double(0.1f) * d * d * d) + coupling;
               const double h = params[i].weight * (2 + 12 * double(0.1f) * d * d);
               d -= g / h;
            }
            p[i] = params[i].center + d;
         }
      }
      return Value(p, 0.);
   }
};

void Run(const char *name, const Chain &f, unsigned minosBudget)
{
   MnUserParameterState state;
   for (unsigned i = 0; i < f.params.size(); ++i)
      state.Add("p" + std::to_string(i), f.params[i].start, f.params[i].step);
   if (f.noise != 0.)
      state.SetPrecision(f.noise);

   const auto min = MnMigrad(f, state, MnStrategy{2})();
   auto point = min.UserState().Params();
   const double value = f.Value(point, 0.);
   const auto beforeMinos = f.calls;
   const auto error = MnMinos(f, min).Minos(0, minosBudget);
   const auto beforeContour = f.calls;
   double maxEndpoint = 0.;
   for (double endpoint : {error.Lower(), error.Upper()}) {
      point[0] = min.UserState().Value(0) + endpoint;
      maxEndpoint = std::max(maxEndpoint, std::abs(f.Profile(point, 1) - value - 1));
   }

   const auto contour = MnContours(f, min).Contour(0, 1, 8);
   double maxContour = 0.;
   for (auto [x, y] : contour()) {
      point[0] = x;
      point[1] = y;
      maxContour = std::max(maxContour, std::abs(f.Profile(point, 2) - value - 1));
   }

   std::cout << name << ' ' << min.IsValid() << ' ' << error.IsValid() << ' ' << error.NFcn() << ' '
             << beforeContour - beforeMinos << ' ' << maxEndpoint << ' ' << contour().size() << ' '
             << contour.NFcn() << ' ' << f.calls - beforeContour << ' ' << maxContour << ' '
             << minosBudget << ' ' << error.AtLowerMaxFcn() << ' ' << error.AtUpperMaxFcn() << '\n';
}

int main(int argc, char **argv)
{
   const unsigned budget = argc > 1 ? std::stoul(argv[1]) : 0;
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   std::cout << "case fit_valid minos_valid minos_count minos_actual minos_error"
                " points contour_count contour_actual contour_error minos_budget lower_at_budget upper_at_budget\n";
   Chain exact;
   exact.offset = 0x1.cd713ap+23;
   exact.params = {
      {0x1.e749fcp+2, -0x1.f3f788p-2, 0x1.1b5a18p-2, -0x1.e96132p-1, 0x1.7e10866666666p-2},
      {0x1.0cacaap+4, -0x1.bdd47ep-1, 0x1.750ef2p-2, 0x1.589c38p+1, 0x1.4a1a286666666p-2},
      {0x1.31aa0ep+3, 0x1.6fc044p+0, 0x1.503c0ap-2, 0x1.c68eap-4, 0x1.197b59999999ap+0},
   };
   Run("exact", exact, budget);

   Chain noisy;
   noisy.offset = 0x1.2c32bep+12;
   noisy.noise = 1e-7;
   noisy.params = {
      {0x1.8b106ep+3, 0x1.56e658p+0, 0x1.0fa9bap-4, -0x1.0852fp+1, 0x1.89390e6666666p-2},
      {0x1.f1edc2p+3, 0x1.7c23b6p+0, 0x1.0a04aep-2, 0x1.adb61p-1, 0x1.056d276666666p-2},
      {0x1.4759fep+4, 0x1.d83c8p-5, 0x1.d4878ep-5, -0x1.d3911ep-1, 0x1.df14946666666p-2},
      {0x1.2a22bp+4, -0x1.0103b8p+0, 0x1.50c51ap-2, 0x1.cd63bep+0, 0x1.51728b3333333p-1},
   };
   Run("noisy", noisy, budget);
}
