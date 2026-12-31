// Prints the examples of negative-seed-edm and covariance-shift-status.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cstdio>
using namespace ROOT::Minuit2;
struct Quadric : FCNBase {
   double a;
   mutable int calls = 0;
   Quadric(double x) : a(x) {}
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override { ++calls; return a * p[0] * p[0] + p[1] * p[1]; }
};
struct Concave : FCNBase {
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override { return 5. - p[0] * p[0]; }
};
int main()
{
   MnPrint::SetGlobalLevel(-1);
   Quadric bowl(1.), saddle(-1.);
   MnUserParameters p;
   p.Add("x", 1., 1.);
   p.Add("y", -1., 1.);
   MnUserCovariance cov(2);
   cov(0, 0) = cov(1, 1) = 1.;
   cov(0, 1) = 2.;
   for (int s : {0, 1, 2}) {
      const auto m = MnMigrad(bowl, MnUserParameterState(p, cov), MnStrategy(s))();
      std::printf("bowl, strategy %d: valid %d, x %.3f, y %.3f, EDM %.3g, covariance status %d, calls %d\n", s, m.IsValid(),
                  m.UserState().Value(0), m.UserState().Value(1), m.Edm(), m.UserState().CovarianceStatus(), m.NFcn());
   }
   MnUserParameters c;
   c.Add("x", 1., 0.1);
   for (int s : {0, 1, 2}) {
      const auto m = MnMigrad(Concave{}, c, MnStrategy(s))();
      std::printf("5 - x^2, strategy %d: valid %d, x %.3g, EDM %.3g\n", s, m.IsValid(), m.UserState().Value(0), m.Edm());
   }
   MnUserParameters q;
   q.Add("x", 0., 1.);
   q.Add("y", 0., 1.);
   const auto h = MnHesse()(saddle, MnUserParameterState(q));
   std::printf("saddle, HESSE: covariance status %d, errors %.3f %.3f\n", h.CovarianceStatus(), h.Error(0), h.Error(1));
}
