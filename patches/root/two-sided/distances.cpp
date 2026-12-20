// Precision of the stored angle, including both orientations of a unit interval.
#include "Minuit2/MnMachinePrecision.h"
#include "Minuit2/MnParameterTransformation.h"
#include <algorithm>
#include <cmath>
#include <cstdio>

int main()
{
   const ROOT::Minuit2::SinParameterTransformation map;
   const ROOT::Minuit2::MnMachinePrecision prec;
   for (int decade = 1; decade <= 14; ++decade) {
      double worst = 0., derivative = 0.;
      const double scale = std::pow(10., -decade);
      for (int i = 0; i < 2048; ++i) {
         const double d = scale * (1. + 9. * i / 2048.);
         if (d > .5)
            break;
         for (int sign : {-1, 1}) {
            const double lower = sign > 0 ? 0. : -1.;
            const double upper = lower + 1.;
            const double u = map.Ext2int(sign * d, upper, lower, prec);
            const double x = map.Int2ext(u, upper, lower);
            const double slope = map.DInt2Ext(u, upper, lower);
            if (!std::isfinite(x) || !std::isfinite(slope))
               return 1;
            worst = std::max(worst, std::abs(sign * x / d - 1.));
            derivative = std::max(derivative, std::abs(slope / std::sqrt(d * (1. - d)) - 1.));
         }
      }
      std::printf("%.0e %.9g %.9g\n", scale, worst, derivative);
   }
}
