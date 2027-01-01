// MIGRAD with an FCN written for FUMILI: HasGradient() is true but Gradient(x) returns the cached, empty vector.
#include "common.h"
#include <Minuit2/FumiliStandardChi2FCN.h>
#include <Minuit2/ParametricFunction.h>
struct Line : ParametricFunction {
   Line() : ParametricFunction(1) {}
   double operator()(std::vector<double> const &p) const override { return p[0] + p[1] * par[0]; }
   using ParametricFunction::operator();
   double Up() const override { return 1.; }
};
int main()
{
   Line line;
   std::vector<double> x{0, 1, 2, 3}, y{1, 3, 5.1, 6.9}, v{1, 1, 1, 1};
   FumiliStandardChi2FCN fcn(line, y, x, v);
   FunctionMinimum min = MnMigrad(fcn, two())();
   std::cout << "RESULT valid " << min.IsValid() << " at " << min.UserState().Value(0) << " " << min.UserState().Value(1) << '\n';
}
