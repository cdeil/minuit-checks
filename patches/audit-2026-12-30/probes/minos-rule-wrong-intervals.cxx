// Three fits of the valley family at other offsets where the MINOS rule returns a wrong interval of y as valid.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <vector>
using namespace ROOT::Minuit2;
struct Valley : FCNBase {
   double offset = 0., a = 1., c = 1.;
   double operator()(const std::vector<double> &p) const override
   {
      const double t = p[1] - p[0] * p[0];
      return offset + a * p[0] * p[0] + c * t * t;
   }
   double Up() const override { return 1.; }
};
static void run(double offset, double a, double c, double x, double y, double err, unsigned strategy, double precision)
{
   Valley fcn;
   fcn.offset = offset;
   fcn.a = a;
   fcn.c = c;
   MnUserParameterState state;
   state.Add("x", x, err);
   state.Add("y", y, err);
   if (precision > 0)
      state.SetPrecision(precision);
   FunctionMinimum min = MnMigrad(fcn, state, MnStrategy(strategy))();
   const double eps2 = min.UserState().Precision().Eps2();
   std::printf("offset=%g a=%g c=%g start=(%g, %g) err=%g strategy=%u precision=%g: fit valid=%d covstatus=%d at (%.4f, %.4f), machine limit of the EDM %.3g, function resolution eps*|F| = %.3g Up",
               offset, a, c, x, y, err, strategy, precision, int(min.IsValid()), min.UserState().CovarianceStatus(), min.UserState().Value(0),
               min.UserState().Value(1), eps2 * offset, min.UserState().Precision().Eps() * offset);
   if (min.IsValid()) {
      const MinosError e = MnMinos(fcn, min).Minos(1);
      std::printf(" | MINOS y valid=%d ends=[%.4f, %.4f] exact=[%.4f, %.4f], x at the upper end %.4f", int(e.IsValid()),
                  min.UserState().Value(1) + e.Lower(), min.UserState().Value(1) + e.Upper(), -1 / std::sqrt(c), 1 / a + a / (4 * c), e.UpperState().Value(0));
   }
   std::printf("\n");
}
int main()
{
   MnPrint::SetGlobalLevel(-1);
   run(2.9e5, 1., 50., -1., -2., 0.5, 1, 1e-7);
   run(7.3e5, 2., 50., -1., -1., 0.5, 1, 1e-7);
   run(2.9e7, 1., 50., -1., 2., 1., 1, 0.);
   run(1370., 1., 5., -1., -1., 1., 1, 1e-7);
   run(1.0007e8, 1., 100., 1., 1., 0.5, 2, 0.);
}
