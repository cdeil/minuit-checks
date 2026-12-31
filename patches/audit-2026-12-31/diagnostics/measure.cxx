#include <Minuit2/ContoursError.h>
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnContours.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

namespace {

std::uint64_t Hash(std::uint64_t hash, double x)
{
   std::uint64_t bits;
   static_assert(sizeof(bits) == sizeof(x));
   std::memcpy(&bits, &x, sizeof(x));
   return (hash ^ bits) * UINT64_C(1099511628211);
}

struct Model : FCNBase {
   int kind{};
   double k{};
   mutable unsigned int calls{};
   mutable std::vector<double> first;
   mutable double firstValue{};
   mutable std::uint64_t hash{};
   double Up() const override { return 1.; }

   void Reset() const
   {
      calls = 0;
      first.clear();
      hash = UINT64_C(14695981039346656037);
   }

   double operator()(const std::vector<double> &p) const override
   {
      const auto x = p[0], y = p[1], z = p[2];
      const double x2 = x * x, y2 = y * y;
      const double nuisanceResidual = z - 0.1 * (x + y);
      const double nuisance = nuisanceResidual * nuisanceResidual;
      double value;
      switch (kind) {
      case 0:
         value = x2 + (y - k * x) * (y - k * x);
         break;
      case 1:
         value = x2 + (y - k * x2) * (y - k * x2);
         break;
      case 2:
         value = (1. - std::exp(-k * x2)) + y2;
         break;
      case 3:
         value = x2 + (1. - std::exp(-k * y2));
         break;
      default:
         value = x2 + y2 + k * x2 * y2;
         break;
      }
      value += nuisance;
      if (calls++ == 0) {
         first = p;
         firstValue = value;
      }
      for (double coordinate : p)
         hash = Hash(hash, coordinate);
      return value;
   }
};

void PrintMinimum(const FunctionMinimum &min)
{
   std::cout << ' ' << min.IsValid() << ' ' << min.IsAboveMaxEdm() << ' ' << min.HasReachedCallLimit() << ' '
             << min.Fval() << ' ' << min.Edm() << ' ' << min.NFcn() << ' ' << min.Error().GetStatus() << ' '
             << min.Error().Dcovar();
   for (double value : min.UserState().Params())
      std::cout << ' ' << value;
   for (double error : min.UserState().Errors())
      std::cout << ' ' << error;
   if (min.UserState().HasCovariance()) {
      const auto &cov = min.UserCovariance();
      for (unsigned int i = 0; i < cov.Nrow(); ++i)
         for (unsigned int j = 0; j <= i; ++j)
            std::cout << ' ' << cov(i, j);
   }
}

void PrintMinos(const MinosError &error)
{
   std::cout << ' ' << error.Parameter() << ' ' << error.NFcn() << ' ' << error.Min() << ' '
             << error.Lower() << ' ' << error.Upper() << ' ' << error.LowerValid() << ' ' << error.UpperValid() << ' '
             << error.AtLowerLimit() << ' ' << error.AtUpperLimit() << ' ' << error.AtLowerMaxFcn() << ' '
             << error.AtUpperMaxFcn() << ' ' << error.LowerNewMin() << ' ' << error.UpperNewMin();
}

void SetStart(MnUserParameterState &state, double limit, unsigned int id)
{
   if (id % 4 == 0) {
      state.SetLowerLimit("x", -limit);
      state.SetValue("x", -limit);
   } else if (id % 4 == 1) {
      state.SetValue("x", limit);
      state.SetLimits("x", -limit, limit);
   } else {
      state.SetLimits("x", -limit, limit);
      if (id % 4 == 2)
         state.SetValue("x", -limit + 1.e-10 * limit);
   }
}

} // namespace

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   const unsigned int batch = argc > 1 ? std::stoul(argv[1]) : 0;
   unsigned int id = 0;
   unsigned int validFits = 0;
   unsigned int successfulHesse = 0;
   unsigned int validMinos = 0;
   unsigned int validProfiles = 0;
   unsigned int completeContours = 0;
#ifdef CHECK_CONTOUR_STATUS
   unsigned int statusCounts[8] = {};
#endif
#ifdef CHECK_SEED_START
   unsigned int startMatches = 0;
   unsigned int startDiffersFromRequested = 0;
   unsigned int startDiffersFromSeed = 0;
#endif
   std::cout << std::hexfloat;

   for (int kind = 0; kind < 5; ++kind)
      for (double k : {0.01, 0.1, 0.5, 1., 2., 5., 20., 100.})
         for (double limx : {0.2, 0.5, 0.8, 1.1, 2., 5., 100.})
            for (double limy : {0.2, 0.5, 0.8, 1.1, 2., 5., 100.}) {
               Model model;
               model.kind = kind;
               model.k = k;
               MnUserParameterState state;
               state.Add("x", 0., 0.1);
               state.Add("y", 0., 0.1, -limy, limy);
               state.Add("z", 0., 0.1);
               if (batch % 2 == 0 || id % 2 == 1)
                  state.Fix("z");
               if (batch == 0)
                  state.SetLimits("x", -limx, limx);
               else
                  SetStart(state, limx, id);
               if (batch > 1 && id % 5 == 0)
                  state.SetPrecision(1.e-7);
               const auto strategy = MnStrategy{batch % 3};

               model.Reset();
               auto min = MnMigrad(model, state, strategy)();
               std::cout << id++ << " M " << model.calls << ' ' << model.hash;
               PrintMinimum(min);
               std::cout << '\n';
#ifdef CHECK_SEED_START
               const auto &seed = min.Seed();
               if (seed.EvaluatedStart()) {
                  const auto &initial = *seed.EvaluatedStart();
                  const auto external = seed.Trafo()(initial.Vec());
                  startMatches += external == model.first && initial.Fval() == model.firstValue;
                  startDiffersFromRequested += external != state.Params();
                  startDiffersFromSeed += external != seed.Trafo()(seed.Parameters().Vec());
               }
#endif
               if (!min.IsValid())
                  continue;
               ++validFits;

               model.Reset();
               MnHesse{strategy}(model, min);
               std::cout << "H " << model.calls << ' ' << model.hash;
               PrintMinimum(min);
               std::cout << '\n';
               successfulHesse += min.HasValidCovariance();
               if (!min.IsValid() || !min.HasValidCovariance())
                  continue;
               ++validProfiles;

               model.Reset();
               const auto minos = MnMinos(model, min, strategy).Minos(0);
               validMinos += minos.IsValid();
               std::cout << "P " << model.calls << ' ' << model.hash;
               PrintMinos(minos);
               std::cout << '\n';

               model.Reset();
               const auto contour = MnContours(model, min, strategy).Contour(0, 1, 16);
               std::cout << "C " << model.calls << ' ' << model.hash << ' ' << contour.NFcn() << ' '
                         << contour().size();
               PrintMinos(contour.XMinosError());
               PrintMinos(contour.YMinosError());
               for (const auto &[x, y] : contour())
                  std::cout << ' ' << x << ' ' << y;
               std::cout << '\n';
               completeContours += contour().size() == 16;
#ifdef CHECK_CONTOUR_STATUS
               ++statusCounts[static_cast<unsigned int>(contour.GetStatus())];
#endif
            }

   std::cerr << "batch " << batch << " fits " << id << " valid MIGRAD " << validFits << " valid HESSE covariance "
             << successfulHesse << " profiled " << validProfiles << " valid MINOS x " << validMinos
             << " contours of 16 points " << completeContours << '\n';
#ifdef CHECK_CONTOUR_STATUS
   std::cerr << "contour status [unavailable complete minosX minosY endpoint boundary calls insertion]";
   for (unsigned int count : statusCounts)
      std::cerr << ' ' << count;
   std::cerr << '\n';
#endif
#ifdef CHECK_SEED_START
   std::cerr << "seed start equals callback " << startMatches << " differs from requested " << startDiffersFromRequested
             << " differs from seed " << startDiffersFromSeed << '\n';
   if (startMatches != id)
      return 1;
#endif
}
