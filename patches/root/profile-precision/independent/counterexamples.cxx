// Three independent checks for recovered MINOS endpoints.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <string_view>
#include <vector>

using namespace ROOT::Minuit2;

enum class Model { Shoulder, Wells, Gaussian };

struct Objective : FCNBase {
   const Model model;
   const bool single;
   mutable unsigned calls = 0;

   Objective(Model model, bool single) : model(model), single(single) {}

   template<class T>
   T Eval(T x, T y, bool relative = false) const
   {
      if (model == Model::Shoulder) {
         const T xx = x * x;
         const T d = y - T(0.5) * x - T(0.5) * xx;
         const T px = xx * (1 + T(0.99) * (5 + x * (-8 + 3 * x)));
         const T py = d * d * (T(0.2) + T(2.) * d + T(21.) * d * d);
         return relative ? px + py : T(0.5) * (T(1024.) + px + py);
      }
      if (model == Model::Wells) {
         const T xx = x * x;
         const T z = y - T(0.4) * x / (1 + xx);
         const T branch = T(0.5) + z * (T(0.75) - z * z * T(0.25));
         const T d = z * z - 1;
         const T q = 2 * z;
         return (relative ? T(0.) : T(4096.)) + xx + T(0.1) * d * d * (1 + q + q * q)
                + (T(0.1) - T(0.8) * xx) * branch;
      }
      const T d = x - 1;
      return T(200.) * (std::log(y) + T(0.5) * (4 + d * d) / (y * y));
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      if (single && model == Model::Gaussian) {
         const float d = p[0] - 1.;
         const float y = p[1];
         return 200.f * (std::log(y) + 0.5f * (4.f + d * d) / (y * y));
      }
      return single ? Eval<float>(p[0], p[1]) : Eval<double>(p[0], p[1]);
   }

   double Up() const override { return model == Model::Wells ? 1. : 0.5; }

   double Profile(double x) const
   {
      if (model == Model::Wells)
         return std::min(x * x, 0.1 + (1. - 0.8) * x * x);
      if (model == Model::Shoulder)
         return Up() * Eval(x, 0.5 * x + 0.5 * x * x, true);
      return 100. * std::log1p((x - 1.) * (x - 1.) / 4.);
   }

   bool CheckWells() const
   {
      double mostBelow = 0., largestGridGap = 0., largestAtWellsGap = 0.;
      for (int i = -800; i <= 800; ++i) {
         const double x = i * 0.005;
         const double exact = Profile(x);
         double grid = std::numeric_limits<double>::infinity();
         for (int j = -1500; j <= 1500; ++j)
            grid = std::min(grid, Eval(x, j * 0.001, true));
         const double shift = 0.4 * x / (1. + x * x);
         const double wells = std::min(Eval(x, shift - 1., true), Eval(x, shift + 1., true));
         mostBelow = std::max(mostBelow, exact - grid);
         largestGridGap = std::max(largestGridGap, grid - exact);
         largestAtWellsGap = std::max(largestAtWellsGap, std::abs(wells - exact));
      }
      std::printf("dense grid %.9g below and %.9g above envelope, exact wells within %.9g\n",
                  mostBelow, largestGridGap, largestAtWellsGap);
      return mostBelow < 1.e-12 && largestGridGap < 1.e-5 && largestAtWellsGap < 1.e-12;
   }
};

int main(int argc, char **argv)
{
   if (argc < 2) {
      std::fputs("usage: counterexamples shoulder|wells|budget [single=1] [maxcalls=0] [log=-1]\n", stderr);
      return 2;
   }
   const std::string_view input = argv[1];
   if (input != "shoulder" && input != "wells" && input != "budget")
      return 2;
   const Model model = input == "shoulder" ? Model::Shoulder : input == "wells" ? Model::Wells : Model::Gaussian;
   const bool single = argc < 3 || std::atoi(argv[2]);
   const unsigned budget = argc > 3 ? std::strtoul(argv[3], nullptr, 10) : 0;
   MnPrint::SetGlobalLevel(argc > 4 ? std::atoi(argv[4]) : -1);
   const Objective f(model, single);
   MnUserParameterState state;
   if (model == Model::Shoulder) {
      state.Add("x", 0., 0.2);
      state.Add("y", 0.03, 0.2);
   } else if (model == Model::Wells) {
      state.Add("x", 0., 0.13);
      state.Add("y", -1., 0.13);
      state.SetLimits(1, -1.5, 1.5);
      if (!f.CheckWells())
         return 3;
   } else {
      state.Add("x", 1., 0.1);
      state.Add("y", 2., 0.1);
      state.SetLowerLimit(1, 0.1);
   }
   if (single)
      state.SetPrecision(1.e-7);
   const MnStrategy strategy(1);
   const auto minimum = MnMigrad(f, state, strategy)();
   if (!minimum.IsValid())
      return 3;

   const unsigned before = f.calls;
   const MnCross upper = MnMinos(f, minimum, strategy).Upval(0, budget);
   const MinosError error(0, minimum.UserState().Value(0), MnCross(), upper);
   const double center = minimum.UserState().Value(0);
   const double x = center + error.Upper();
   const double exact = model == Model::Shoulder ? 1. : model == Model::Wells ? std::sqrt(4.5)
                                                            : 1. + 2. * std::sqrt(std::expm1(0.005));
   std::printf("best x %.12g, y %.12g, covariance status %d\n",
               center, minimum.UserState().Value(1), minimum.UserState().CovarianceStatus());
   std::printf("upper valid %d, at call limit %d, new minimum %d, calls %u measured and %u reported\n",
               upper.IsValid(), upper.AtMaxFcn(), upper.NewMinimum(), f.calls - before, upper.NFcn());
   std::printf("raw error %.12g, absolute end %.12g, exact %.12g, profile at returned x %.12g Up\n",
               error.Upper(), x, exact, f.Profile(x) / f.Up());
   if (upper.IsValid())
      std::printf("checked nuisance %.12g, recorded function %.12g Up above fitted minimum\n",
                  upper.State().Value(1), (upper.State().Fval() - minimum.Fval()) / f.Up());
}
