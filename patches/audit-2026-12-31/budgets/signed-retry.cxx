#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"

#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

struct Quadratic : FCNBase {
   double operator()(const std::vector<double> &x) const override { return x[0] * x[0]; }
   double Up() const override { return 1.; }
};

int main()
{
   MnPrint::SetGlobalLevel(-1);
   MnUserParameterState state;
   state.Add("x", 1., 0.1);
   auto min = MnMigrad(Quadratic{}, state, MnStrategy{0})(std::numeric_limits<int>::max());
   return min.IsValid() ? 0 : 1;
}
