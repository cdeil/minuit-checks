#include <Minuit2/FCNAdapter.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <cmath>

int main() {
  using namespace ROOT::Minuit2;
  FCNAdapter f([](const double *x) { return x[0]*x[0] + x[1]*x[1]; });
  MnUserParameterState state;
  state.Add("x", -2., 0.1);
  state.Add("y", 1., 0.1);
  auto fit = MnMigrad(f, state)();
  return fit.IsValid() && std::abs(fit.Fval()) < 1e-8 ? 0 : 1;
}
