// A user Hessian of the wrong size (the packed triangle instead of n*n) is not rejected.
#include "common.h"
struct F : Quad {
   bool HasGradient() const override { return true; }
   std::vector<double> Gradient(std::vector<double> const &v) const override
   { std::vector<double> g(v.size()); for (std::size_t i = 0; i < v.size(); ++i) g[i] = 2 * (v[i] - i); return g; }
   bool HasHessian() const override { return true; }
   std::vector<double> Hessian(std::vector<double> const &) const override { return {2, 0, 2, 0, 0, 2}; }
};
int main()
{
   F fcn;
   MnUserParameterState s = two();
   s.Add("c", 1., 1.);
   FunctionMinimum min = MnMigrad(fcn, s)();
   std::cout << "RESULT valid " << min.IsValid() << " error " << min.UserState().Error(2) << '\n';
}
