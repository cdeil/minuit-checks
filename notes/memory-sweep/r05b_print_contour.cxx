// The same with the public operator<< for a contour.
#include "common.h"
struct F : FCNBase {
   double operator()(std::vector<double> const &v) const override { return std::pow(v[0] - 1.7e9, 2) + v[1] * v[1]; }
   double Up() const override { return 1.; }
};
int main()
{
   F fcn;
   MnUserParameterState s;
   s.Add("t", 1.7e9 + 3, 1.);
   s.Add("b", 1., 1.);
   FunctionMinimum min = MnMigrad(fcn, s)();
   std::cout << min.IsValid() << MnContours(fcn, min).Contour(0, 1, 12) << "RESULT ok\n";
}
