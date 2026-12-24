// A family of 12600 smooth fits with a known minimum, one line per fit:
// valley <precision, 0 for the default> <strategy> [factor on the function values] [follow|hesse]
// With "follow", each valid fit is followed by MINOS for x and y and a contour, in a last group of columns: for x
// and for y whether MINOS is valid, lower and upper, then whether the contour is complete, and the function at
// each contour point above its value at the minimum. The exact interval of x is [-1/sqrt(a), 1/sqrt(a)]. The one
// of y is [-1/sqrt(c), 1/a + a/(4c)] if c > a^2/4, with the upper end in the two arms of the valley.
// "hesse" is "follow" with HESSE after the fit and before MINOS.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Valley : FCNBase {
   double offset, a, c;
   mutable int calls = 0;
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const double t = p[1] - p[0] * p[0];
      return offset + a * p[0] * p[0] + c * t * t;
   }
   double Up() const override { return 1.; }
};

int main(int argc, char **argv)
{
   const double eps = argc > 1 ? std::atof(argv[1]) : 1e-7;
   const int strategy = argc > 2 ? std::atoi(argv[2]) : 1;
   MnPrint::SetGlobalLevel(-1);
   const double scale = argc > 3 ? std::atof(argv[3]) : 1.; // multiplies the offsets
   const bool hesse = argc > 4 && std::string(argv[4]) == "hesse";
   const bool follow = hesse || (argc > 4 && std::string(argv[4]) == "follow");
   for (double offset : {100. * scale, 1000. * scale, 1e4 * scale, 1e5 * scale})
      for (double a : {1., 2., 5., 10., 20.})
         for (double c : {1., 2., 5., 10., 20., 50., 100.})
            for (double x0 : {-2., -1., 1., 2., 3.})
               for (double y0 : {-2., -1., 0., 1., 2., 3.})
                  for (double err : {0.1, 0.5, 1.}) {
                     Valley fcn;
                     fcn.offset = offset;
                     fcn.a = a;
                     fcn.c = c;
                     MnUserParameterState state;
                     state.Add("x", x0, err);
                     state.Add("y", y0, err);
                     if (eps > 0)
                        state.SetPrecision(eps);
                     FunctionMinimum min = MnMigrad(fcn, state, MnStrategy(strategy))();
                     const double limit = 2 * std::sqrt(eps > 0 ? eps : 8.88e-16) * std::fabs(min.Fval());
                     std::printf("%g %g %g %g %g %g\t%d %d %d\t%.4g %.4g\t%d\t%.4g %.4g\t%.4g %.4g", offset, a, c, x0, y0, err,
                                 int(min.IsValid()), int(min.IsAboveMaxEdm()), int(min.HasReachedCallLimit()), min.Edm(),
                                 limit, fcn.calls, min.UserState().Value(0), min.UserState().Value(1),
                                 min.UserState().Error(0), min.UserState().Error(1));
                     if (hesse && min.IsValid())
                        MnHesse(1)(fcn, min);
                     if (follow && min.IsValid()) {
                        const MnMinos minos(fcn, min);
                        const auto points = MnContours(fcn, min)(0, 1, 8);
                        const auto above = [&](double x, double y) { return a * x * x + c * (y - x * x) * (y - x * x); };
                        const double atMin = above(min.UserState().Value(0), min.UserState().Value(1));
                        std::printf("\t");
                        for (unsigned i : {0u, 1u}) {
                           const MinosError me = minos.Minos(i);
                           std::printf("%d %.6g %.6g ", int(me.IsValid()), me.Lower(), me.Upper());
                        }
                        std::printf("%d ", int(points.size() == 8));
                        for (const auto &pt : points)
                           std::printf("%s%.4g", &pt == &points.front() ? "" : ",", above(pt.first, pt.second) - atMin);
                        if (points.empty())
                           std::printf("-");
                     }
                     std::printf("\n");
                  }
}
