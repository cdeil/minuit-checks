#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameterState.h>
#include <cmath>
#include <iostream>
#include <vector>

using namespace ROOT::Minuit2;
struct Bowl : FCNBase {
   double unit;
   bool gradient;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      const double x = (p[0] / unit - 1.5) / 0.1;
      const double y = p.size() == 2 ? p[1] - 0.5 : 0.;
      return x * x + y * y;
   }
   bool HasGradient() const override { return gradient; }
   bool HasG2() const override { return gradient; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      std::vector<double> g{200. * (p[0] / unit - 1.5) / unit};
      if (p.size() == 2)
         g.push_back(2. * (p[1] - 0.5));
      return g;
   }
   std::vector<double> G2(const std::vector<double> &p) const override
   {
      std::vector<double> g{200. / (unit * unit)};
      if (p.size() == 2)
         g.push_back(2.);
      return g;
   }
};

int main()
{
   std::cout << "strategy gradient dim unit x sigma cost valid accurate calls\n";
   for (unsigned strategy : {0, 1, 2}) {
      for (bool analytical : {false, true}) {
         for (int n : {1, 2}) {
            for (double unit : {1.e-12, 1., 1.e8, 1.e9, 1.e12}) {
               Bowl f;
               f.unit = unit;
               f.gradient = analytical;
               MnUserParameterState state;
               state.Add("x", 0.3 * unit, 0.1 * unit);
               if (n == 2)
                  state.Add("y", 1., 1.);
               const auto m = MnMigrad(f, state, MnStrategy(strategy))();
               std::cout << strategy << ' ' << analytical << ' ' << n << ' ' << unit << ' '
                         << m.UserState().Value(0) / unit << ' ' << m.UserState().Error(0) / unit << ' '
                         << m.Fval() << ' ' << m.IsValid() << ' ' << m.HasAccurateCovar() << ' ' << m.NFcn() << '\n';
            }
         }
      }
   }
}
