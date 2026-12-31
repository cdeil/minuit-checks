// The smallest examples of the pull request texts.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
using namespace ROOT::Minuit2;
struct Fcn : FCNBase {
   int kind = 0;
   double constant = 0;
   mutable int nan = 0;
   double Up() const override { return kind == 1 ? 0.5 : 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      nan += std::isnan(p[0]);
      if (kind == 0) // two counts
         return constant + 2. * (std::exp(p[0]) - 25. * p[0]) + 2. * (std::exp(p[1]) - 100. * p[1]);
      if (kind == 1) // five counts, linear rate
         return p[0] - 5. * std::log(p[0]);
      const double x = p[0] - 1., y = p[1] - 1.;
      return x * x + y * y + 1.8 * x * y;
   }
};
int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::printf("two counts, exact 3.2189 +- 0.2 and 4.6052 +- 0.1\n");
   for (double constant : {0., 1e4, 1e6, 1e8, 1e10})
      for (unsigned s : {0u, 1u}) {
         Fcn f;
         f.constant = constant;
         MnUserParameterState st;
         st.Add("x", 3., 0.1);
         st.Add("y", 5., 0.1);
         auto m = MnMigrad(f, st, MnStrategy(s))();
         auto u = m.UserState();
         const int calls = m.NFcn();
         const bool valid = m.IsValid();
         MnHesse{}(f, m);
         auto h = m.UserState();
         std::printf("constant %g strategy %u valid %d x %.4f y %.4f MIGRAD errors %.4f %.4f HESSE errors %.4f %.4f calls %d\n",
                     constant, s, valid, u.Value(0), u.Value(1), u.Error(0), u.Error(1), h.Error(0), h.Error(1), calls);
      }
   std::printf("five counts from 100, exact 5 +- 2.236\n");
   for (unsigned s : {0u, 1u, 2u}) {
      Fcn f;
      f.kind = 1;
      MnUserParameterState st;
      st.Add("rate", 100., 1.);
      auto m = MnMigrad(f, st, MnStrategy(s))();
      std::printf("strategy %u valid %d rate %.4f +- %.4f calls %d with NaN %d\n", s, m.IsValid(), m.UserState().Value(0),
                  m.UserState().Error(0), m.NFcn(), f.nan);
   }
   std::printf("correlated parabola, exact error 2.2942\n");
   Fcn f;
   f.kind = 2;
   MnUserParameterState st;
   st.Add("x", 0., 0.1);
   st.Add("y", 0., 0.1);
   for (unsigned s : {0u, 1u}) {
      auto m = MnMigrad(f, st, MnStrategy(s))();
      st = m.UserState();
      std::printf("strategy %u accurate %d error %.4f calls %d\n", s, m.HasAccurateCovar(), st.Error(0), m.NFcn());
   }
}
