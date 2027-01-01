// A user gradient that has only the free parameters.
#include "common.h"
struct F : Quad {
   bool HasGradient() const override { return true; }
   std::vector<double> Gradient(std::vector<double> const &v) const override { return {2 * (v[1] - 1), 2 * (v[2] - 2)}; }
};
int main()
{
   F fcn;
   MnUserParameterState s = two();
   s.Add("c", 1., 1.);
   s.Fix(0u);
   FunctionMinimum min = MnMigrad(fcn, s)();
   std::cout << "RESULT valid " << min.IsValid() << '\n';
}
