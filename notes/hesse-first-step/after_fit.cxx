// HESSE after MIGRAD (strategy 0, 1, 2) and after SIMPLEX, compared with the exact errors.
// usage: after_fit <precision> <fits> <log10 largest constant> <float|noise|exact|zero>; prints one line per HESSE
#define main unused_main
#include "machine_limit.cxx"
#undef main
#include "Minuit2/MnSimplex.h"
#include "Minuit2/MnMatrix.h"
#include "Minuit2/MnPosDef.h"
int main(int, char **argv)
{
   const double eps = std::atof(argv[1]);
   const int nfits = std::atoi(argv[2]);
   const double omax = std::atof(argv[3]);
   const std::string mode = argv[4];
   MnPrint::SetGlobalLevel(-1);
   std::mt19937 rng(7);
   std::uniform_real_distribution<float> u(0, 1);
   for (int k = 0; k < nfits; ++k) {
      const unsigned n = 2 + k % 3;
      TestFcn fcn;
      fcn.single = mode == "float";
      fcn.noise = mode == "noise" ? eps : 0.;
      const float offset = std::pow(10.f, omax * u(rng));
      fcn.offset = mode == "zero" ? 0.f : offset;
      fcn.kind = (k / 3) % 3;
      MnUserParameterState state;
      for (unsigned i = 0; i < n; ++i) {
         fcn.a.push_back(0.5f + 20 * u(rng));
         fcn.c.push_back(-3 + 6 * u(rng));
         fcn.b.push_back(0.5f * u(rng));
         state.Add("p" + std::to_string(i), -3 + 6 * u(rng), 0.1 + u(rng));
      }
      if (eps > 0 && mode != "exact" && mode != "zero")
         state.SetPrecision(eps);
      MnAlgebraicSymMatrix h(n);
      for (unsigned i = 0; i < n; ++i) {
         h(i, i) += 2. * fcn.a[i];
         if (i + 1 < n) {
            if (fcn.kind == 2) h(i + 1, i + 1) += 20. * fcn.b[i];
            else h(i, i + 1) += fcn.b[i];
         }
      }
      Invert(h);
      for (int s = 0; s < 4; ++s) {
         FunctionMinimum min = s < 3 ? MnMigrad(fcn, state, MnStrategy(s))() : MnSimplex(fcn, state, MnStrategy(1))();
         if (!min.IsValid()) { std::printf("%d %d invalid\n", k, s); continue; }
         const long before = fcn.calls;
         MnHesse{s == 2 ? 2u : 1u}(fcn, min);
         double worst = 0;
         for (unsigned i = 0; i < n; ++i)
            worst = std::max(worst, std::fabs(min.UserState().Error(i) / std::sqrt(2. * h(i, i)) - 1.));
         std::printf("%d %d %d %ld %.3g\n", k, s, int(min.HasAccurateCovar()), fcn.calls - before, worst);
      }
   }
}
