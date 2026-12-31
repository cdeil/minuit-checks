#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnSimplex.h>
#include <cstdio>

struct Bowl : ROOT::Minuit2::FCNBase {
   double operator()(const std::vector<double> &x) const override { return 10000. + x[0] * x[0]; }
   double Up() const override { return 1.; }
};

int main()
{
   using namespace ROOT::Minuit2;
   Bowl f;
   MnUserParameterState state;
   state.Add("x", 0., 0.2);
   auto m = MnSimplex(f, state)();
   std::printf("SIMPLEX valid=%d calls=%d x=%g step=%g\n", m.IsValid(), m.NFcn(), m.UserState().Value(0),
               m.Grad().Gstep()(0));
   MnHesse{}(f, m);
   std::printf("HESSE valid=%d calls=%d covariance=%d error=%.12g\n", m.IsValid(), m.NFcn(),
               m.UserState().CovarianceStatus(), m.UserState().Error(0));
}
