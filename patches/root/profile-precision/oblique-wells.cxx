// An analytic profile with arbitrary well separation, finite or infinite nuisance range,
// and either one nuisance coordinate or two rotated through the angle theta.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;

struct Wells : FCNBase {
   double offset, cost, rate, barrier, skew, slope, bend, unit, cosine, sine, weight;
   bool single;

   template<class T>
   T Eval(T x, T y, T z) const
   {
      const auto xx = x * x;
      const auto shift = (T(slope) * x + T(bend) * xx) / (1 + xx);
      const auto u = (T(cosine) * y + T(sine) * z) / T(unit) - shift;
      const auto v = (T(cosine) * z - T(sine) * y) / T(unit);
      const auto s = T(0.5) + u / (1 + u * u);
      const auto d = u * u - 1;
      const auto q = T(skew) * u;
      return T(offset) + xx + T(barrier) * d * d * (1 + q + q * q) +
             (T(cost) - T(rate) * xx) * s + T(weight) * v * v;
   }

   template<class T>
   T At(const std::vector<double> &p) const { return Eval<T>(p[0], p[1], p.size() > 2 ? p[2] : 0.); }

   double operator()(const std::vector<double> &p) const override { return single ? At<float>(p) : At<double>(p); }
   double Up() const override { return 1.; }
};

int main(int argc, char **argv)
{
   const bool single = argc < 2 || std::atoi(argv[1]);
   const int count = argc > 2 ? std::atoi(argv[2]) : 30000;
   const int seed = argc > 3 ? std::atoi(argv[3]) : 949;
   const int only = argc > 4 ? std::atoi(argv[4]) : -1;
   MnPrint::SetGlobalLevel(-1);
   std::mt19937 rng(seed);
   // Specify the conversion for matching variates on different standard libraries.
   auto draw = [&]() { return (rng() + 0.5) / 4294967296.; };
   std::puts("id single strat off cost rate barrier skew slope bend unit theta weight radius start valid cov gap x0 y0 z0 lo hi true_lo true_hi fit_lo fit_hi valid_lo valid_hi limit_lo limit_hi max_lo max_hi new_lo new_hi calls");
   for (int id = 0; id < count; ++id) {
      Wells f;
      f.single = single;
      const unsigned strategy = 1u + rng() % 2;
      f.offset = std::ldexp(1., 3 + rng() % 10);
      f.cost = 0.06 + 0.35 * draw();
      f.rate = 0.46 + 0.43 * draw();
      f.barrier = std::pow(10., -2.6 + 4.2 * draw());
      f.skew = -2. + 4. * draw();
      f.slope = -0.5 + draw();
      f.bend = -0.25 + 0.5 * draw();
      f.unit = std::pow(10., -2. + 4. * draw());
      const bool rotated = id % 2;
      const double theta = rotated ? 1.57 * draw() : 0.;
      f.cosine = std::cos(theta);
      f.sine = std::sin(theta);
      f.weight = std::pow(10., -1. + 4. * draw());
      const double radius = (id / 2) % 2 ? 1.5 * std::pow(10., 2. * draw()) : 0.;
      const double x = id % 5 == 0 ? 0. : -0.1 + 0.2 * draw();
      if (only >= 0 && id != only)
         continue;
      MnUserParameterState state;
      state.Add("x", x, 0.13);
      state.Add("y", -f.cosine * f.unit, 0.13 * f.unit);
      if (rotated)
         state.Add("z", -f.sine * f.unit, 0.13 * f.unit);
      if (radius > 0.)
         for (unsigned j = 1; j < state.VariableParameters(); ++j)
            state.SetLimits(j, -radius * f.unit, radius * f.unit);
      if (single)
         state.SetPrecision(1.e-7);
      const auto fit = MnMigrad(f, state, MnStrategy(strategy))();
      const auto p = fit.UserState().Params();
      const double gap = f.At<double>(p) - f.offset;
      const auto end = [&](double level) { return std::sqrt((level - f.cost) / (1. - f.rate)); };
      MinosError e;
      if (fit.IsValid())
         e = MnMinos(f, fit, strategy).Minos(0);
      std::printf("%d %d %u %.0f %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %d %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %d %d %d %d %d %d %d %d %u\n",
                  id, single, strategy, f.offset, f.cost, f.rate, f.barrier, f.skew, f.slope, f.bend, f.unit, theta, f.weight, radius, x,
                  fit.IsValid(), fit.UserState().CovarianceStatus(), gap, p[0], p[1], p.size() > 2 ? p[2] : 0.,
                  fit.IsValid() ? p[0] + e.Lower() : 0., fit.IsValid() ? p[0] + e.Upper() : 0., -end(1.), end(1.), -end(1. + gap), end(1. + gap),
                  e.LowerValid(), e.UpperValid(), e.AtLowerLimit(), e.AtUpperLimit(), e.AtLowerMaxFcn(), e.AtUpperMaxFcn(), e.LowerNewMin(), e.UpperNewMin(), e.NFcn());
   }
}
