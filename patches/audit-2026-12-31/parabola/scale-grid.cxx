// A known rising crossing at one in signed, normalized coordinates.
#include "Minuit2/FCNBase.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnFunctionCross.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnStrategy.h"
#include "Minuit2/MnUserParameterState.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;

struct Tail : FCNBase {
   int shape;
   double unit, up, offset, width;
   mutable unsigned calls = 0;

   double Level(double x) const
   {
      x = std::abs(x / unit);
      switch (shape) {
      case 0: return x;
      case 1: return (x <= width ? x * x / width : 2. * x - width) / (2. - width);
      case 2: return x * x;
      case 3: return 1.25 * x / (0.25 + x);
      default: return x * x * x;
      }
   }
   double Up() const override { return up; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return offset + up * Level(p[0]);
   }
};

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::mt19937 draws(92471);
   auto uniform = [&] { return draws() / 4294967296.; };
   const int count = argc > 1 ? std::atoi(argv[1]) : 500000;
   const int only = argc > 2 ? std::atoi(argv[2]) : -1;
   for (int i = 0; i < count; ++i) {
      Tail f;
      f.shape = i % 5;
      const int exponent = int(121 * uniform()) - 60;
      const double scale = std::ldexp(0.5 + uniform(), exponent);
      f.unit = i % 2 == 0 ? scale : -scale;
      f.up = std::ldexp(1., int(161 * uniform()) - 80);
      const int power = int(54 * uniform());
      f.offset = i % 3 == 0 ? 0. : std::ldexp(i % 3 == 1 ? f.up : -f.up, power);
      f.width = 0.01 + 0.93 * uniform();
      const double mid = f.unit * (0.125 + 1.875 * uniform());
      const double step = f.unit * (0.125 + 1.875 * uniform());
      if (only >= 0 && i != only)
         continue;
      MnUserParameterState state;
      state.Add("x", mid, std::abs(step));
      state.Fix(0);
      if (i % 7 == 0)
         state.SetPrecision(1.e-7);
      const unsigned index = 0;
      const auto cross = MnFunctionCross(f, state, f.offset, MnStrategy{1})({&index, 1}, {&mid, 1}, {&step, 1}, .01, 100);
      const double x = mid + cross.Value() * step;
      std::printf("%d %d %d %u %u %a %a\n", i, power, int(cross.IsValid()), cross.NFcn(), f.calls, x / f.unit,
                  f.Level(x) - 1.);
   }
}
