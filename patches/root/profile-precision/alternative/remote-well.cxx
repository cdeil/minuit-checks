// The global conditional profile is min(x*x, 0.1 + x*x/8).
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string_view>
#include <vector>

using namespace ROOT::Minuit2;

class Wells : public FCNBase {
public:
   Wells(bool singlePrecision, bool stiff) : fSinglePrecision(singlePrecision), fStiff(stiff) {}

   template <class T>
   T Eval(T x, T y) const
   {
      const T squared = x * x;
      const T nuisance = y - T(0.5) * x / (1 + squared);
      const T weight = T(0.5) + nuisance / (1 + nuisance * nuisance);
      const T well = nuisance * nuisance - 1;
      if (fStiff)
         return T(1024.) + squared + T(32.) * well * well + (T(0.1) - T(0.875) * squared) * weight;
      const T skew = T(1.25) * nuisance;
      return T(16.) + squared + T(0.125) * well * well * (1 + skew + skew * skew)
             + (T(0.1) - T(0.875) * squared) * weight;
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return fSinglePrecision ? Eval<float>(p[0], p[1]) : Eval<double>(p[0], p[1]);
   }

   double Up() const override { return 1.; }
   mutable unsigned int calls = 0;

private:
   bool fSinglePrecision, fStiff;
};

int main(int argc, char **argv)
{
   const bool single = argc < 2 || std::string_view(argv[1]) != "double";
   MnPrint::SetGlobalLevel(-1);
   const Wells f(single, argc > 2 && std::string_view(argv[2]) == "stiff");
   MnUserParameterState state;
   state.Add("x", 0., 0.13);
   state.Add("y", -1., 0.13);
   if (single)
      state.SetPrecision(1.e-7);
   const auto minimum = MnMigrad(f, state)();
   if (!minimum.IsValid())
      return 1;

   const unsigned int before = f.calls;
   const MnCross upper = MnMinos(f, minimum, 1).Upval(0);
   const double x = minimum.UserState().Value(0) + upper.State().Error(0) * (1 + upper.Value());
   const double y = upper.State().Value(1);
   const double profile = std::min(x * x, 0.1 + x * x / 8.);
   const double exact = std::sqrt(8. * (f.Up() - 0.1));
   std::printf("valid %d reported %u evaluated %u exact %.12g\n", upper.IsValid(), upper.NFcn(), f.calls - before, exact);
   if (upper.IsValid())
      std::printf("upper %.12g profile %.12g Up checked-local %.12g Up at y %.12g\n",
                  x, profile, f.Eval(x, y) - f.Eval(0., -1.), y);
}
