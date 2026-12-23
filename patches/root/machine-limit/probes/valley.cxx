// A family of 12600 smooth fits with a known minimum, one line per fit: valley <precision, 0 for the default> <strategy> [factor on the function values]
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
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
                     std::printf("%g %g %g %g %g %g\t%d %d %d\t%.4g %.4g\t%d\t%.4g %.4g\t%.4g %.4g\n", offset, a, c, x0, y0, err,
                                 int(min.IsValid()), int(min.IsAboveMaxEdm()), int(min.HasReachedCallLimit()), min.Edm(),
                                 limit, fcn.calls, min.UserState().Value(0), min.UserState().Value(1),
                                 min.UserState().Error(0), min.UserState().Error(1));
                  }
}
