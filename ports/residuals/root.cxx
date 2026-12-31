#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnFumiliMinimize.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cstddef>
#include <numeric>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

using Evaluate = void (*)(const double *, double *);

namespace {
struct Fit {
   double *x;
   double *errors;
   double fval;
   std::size_t nfcn;
   int valid;
   int call_limit;
   int unproven;
   int covariance;
};

struct Profile {
   std::size_t parameter;
   double up;
   Evaluate residual;
   double lower;
   double upper;
   int lower_valid;
   int upper_valid;
   std::size_t nfcn;
};

class ScalarProfile final : public FCNBase {
   Evaluate residual;
   double up;
   mutable std::vector<double> r;

public:
   ScalarProfile(std::size_t nobs, Evaluate fun, double increment) : residual(fun), up(increment), r(nobs) {}
   double Up() const override { return up; }
   double operator()(const std::vector<double> &p) const override
   {
      residual(p.data(), r.data());
      return std::inner_product(r.begin(), r.end(), r.begin(), 0.0);
   }
};

class ResidualFcn final : public FumiliFCNBase {
   std::size_t n, m;
   Evaluate residual, jacobian;
   mutable std::vector<double> r;
   std::vector<double> j;

public:
   ResidualFcn(std::size_t npar, std::size_t nobs, Evaluate fun, Evaluate jac)
      : FumiliFCNBase(npar), n(npar), m(nobs), residual(fun), jacobian(jac), r(m), j(n * m)
   {}

   double Up() const override { return 1.0; }

   double operator()(const std::vector<double> &p) const override
   {
      residual(p.data(), r.data());
      return std::inner_product(r.begin(), r.end(), r.begin(), 0.0);
   }

   void EvaluateAll(const std::vector<double> &p) override
   {
      SetFCNValue((*this)(p));
      jacobian(p.data(), j.data());
      auto &gradient = Gradient();
      auto &hessian = Hessian();
      std::fill(gradient.begin(), gradient.end(), 0.0);
      std::fill(hessian.begin(), hessian.end(), 0.0);
      for (std::size_t row = 0; row < m; ++row) {
         for (std::size_t a = 0; a < n; ++a) {
            const double twice = 2.0 * j[row * n + a];
            gradient[a] += twice * r[row];
            for (std::size_t b = 0; b <= a; ++b)
               hessian[a * (a + 1) / 2 + b] += twice * j[row * n + b];
         }
      }
   }
};
} // namespace

extern "C" int run_fumili(std::size_t n, std::size_t m, const double *start, const double *step,
                          std::size_t limit, double tolerance, Evaluate residual, Evaluate jacobian, Fit &out,
                          Profile *profile)
{
   MnPrint::SetGlobalLevel(-1);
   MnUserParameters p;
   for (std::size_t i = 0; i < n; ++i)
      p.Add("p" + std::to_string(i), start[i], step[i]);

   ResidualFcn f(n, m, residual, jacobian);
   auto run = MnFumiliMinimize(f, MnUserParameterState(p));
   auto result = run(limit, tolerance);
   const auto &state = result.UserState();
   const auto values = state.Params();
   const auto errors = state.Errors();
   std::copy(values.begin(), values.end(), out.x);
   std::copy(errors.begin(), errors.end(), out.errors);
   out.fval = result.Fval();
   out.nfcn = result.NFcn();
   out.valid = result.IsValid();
   out.call_limit = result.HasReachedCallLimit();
   out.unproven = 0;
   out.covariance = state.CovarianceStatus();
   if (profile && result.IsValid()) {
      const ScalarProfile model(m, profile->residual, profile->up);
      result.SetErrorDef(profile->up);
      const auto errors = MnMinos(model, result).Minos(profile->parameter, limit);
      profile->lower = errors.Lower();
      profile->upper = errors.Upper();
      profile->lower_valid = errors.LowerValid();
      profile->upper_valid = errors.UpperValid();
      profile->nfcn = errors.NFcn();
   }
   return 0;
}
