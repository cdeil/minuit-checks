// Browser interface to the unmodified standalone Minuit2 library.
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMachinePrecision.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnParameterTransformation.h>
#include <Minuit2/MnSimplex.h>
#include <Minuit2/MnUserParameterState.h>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

namespace {
struct Valley final : FCNBase {
   mutable std::vector<double> calls;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override {
      const auto x = p[0], y = p[1];
      const double z = (y - .45 * x - .18 * x * x) / .55;
      const double f = x * x + z * z;
      calls.insert(calls.end(), {x, y, f});
      return f;
   }
};
struct Bounded final : FCNBase {
   explicit Bounded(double target) : target(target) {}
   double target;
   mutable int calls = 0;
   mutable double first = 0.;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override {
      if (calls++ == 0) first = p[0];
      const double z = p[0] - target;
      return z * z;
   }
   bool HasGradient() const override { return true; }
   std::vector<double> Gradient(const std::vector<double> &p) const override {
      return {2 * (p[0] - target)};
   }
};
std::vector<double> result;
}

extern "C" const double *bounded(double start, double upper, double target) {
   Bounded f(target);
   MnUserParameterState state;
   state.Add("x", start, .1, 0., upper);
   const auto m = MnMigrad(f, state)();
   result = {f.first, m.UserState().Value(0), m.Fval(), double(f.calls), double(m.IsValid())};
   return result.data();
}

extern "C" double convert(double x, double lower, double upper) {
   SinParameterTransformation t;
   const double u = t.Ext2int(x, upper, lower, MnMachinePrecision{});
   return t.Int2ext(u, upper, lower);
}

extern "C" const double *runFit(int method, double x, double y) {
   Valley f;
   MnUserParameterState start;
   start.Add("x", x, .1);
   start.Add("y", y, .1);
   auto m = method == 1 ? MnSimplex(f, start)() : MnMigrad(f, start)();
   result.assign(14, std::numeric_limits<double>::quiet_NaN());
   bool valid = m.IsValid();
   if (method >= 2) f.calls.clear();
   if (valid && method == 2) {
      MnHesse{}(f, m);
      valid = m.IsValid() && m.HasValidCovariance() && !m.HesseFailed();
   } else if (valid && method == 3) {
      MnMinos minos(f, m);
      for (unsigned i = 0; i < 2; ++i) {
         const auto error = minos.Minos(i);
         result[9 + 2*i] = error.Lower();
         result[10 + 2*i] = error.Upper();
         valid = valid && error.IsValid();
      }
   }
   const auto &state = m.UserState();
   result[0] = valid;
   result[1] = state.Value(0);
   result[2] = state.Value(1);
   result[3] = m.Fval();
   result[4] = state.Error(0);
   result[5] = state.Error(1);
   if (state.HasCovariance()) {
      result[6] = state.Covariance()(0, 0);
      result[7] = state.Covariance()(0, 1);
      result[8] = state.Covariance()(1, 1);
   }
   result[13] = f.calls.size() / 3;
   result.insert(result.end(), f.calls.begin(), f.calls.end());
   return result.data();
}
