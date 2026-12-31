#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <iostream>

using namespace ROOT::Minuit2;

namespace {

/// Convex quadratic with a rank-one correlation term and known external Hessian.
struct Quadratic : FCNBase {
   std::vector<double> center;
   std::vector<double> weight;
   double coupling{};
   double up{};
   mutable unsigned int objectiveCalls{};
   mutable unsigned int hessianCalls{};

   double Up() const override { return up; }
   bool HasGradient() const override { return true; }
   bool HasHessian() const override { return true; }

   double operator()(const std::vector<double> &p) const override
   {
      ++objectiveCalls;
      double sum = 0., quadratic = 0.;
      for (unsigned int i = 0; i < p.size(); ++i) {
         const double d = p[i] - center[i];
         sum += d;
         quadratic += weight[i] * d * d;
      }
      return quadratic + coupling * sum * sum;
   }

   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      double sum = 0.;
      for (unsigned int i = 0; i < p.size(); ++i)
         sum += p[i] - center[i];
      std::vector<double> gradient(p.size());
      for (unsigned int i = 0; i < p.size(); ++i)
         gradient[i] = 2. * (weight[i] * (p[i] - center[i]) + coupling * sum);
      return gradient;
   }

   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      ++hessianCalls;
      std::vector<double> hessian(p.size() * p.size(), 2. * coupling);
      for (unsigned int i = 0; i < p.size(); ++i)
         hessian[i * p.size() + i] += 2. * weight[i];
      return hessian;
   }
};

void PrintState(const MnUserParameterState &state)
{
   std::cout << ' ' << state.IsValid() << ' ' << state.Fval() << ' ' << state.Edm()
             << ' ' << state.HasCovariance() << ' ' << state.CovarianceStatus();
   for (double value : state.Params())
      std::cout << ' ' << value;
   for (double error : state.Errors())
      std::cout << ' ' << error;
   if (state.HasCovariance()) {
      const auto &cov = state.Covariance();
      for (unsigned int i = 0; i < cov.Nrow(); ++i)
         for (unsigned int j = 0; j <= i; ++j)
            std::cout << ' ' << cov(i, j);
   }
}

} // namespace

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   const unsigned int batch = argc > 1 ? std::stoul(argv[1]) : 0;
   unsigned int fits = 0, postFitStates = 0, reportsCorrect = 0, withCovariance = 0, analyses = 0;
   unsigned int reportedCalls = 0, evaluatedCalls = 0, evaluatedHessians = 0;
   std::cout << std::hexfloat;
   for (unsigned int dims : {1u, 2u, 3u, 4u, 5u, 6u})
      for (double up : {0.5, 1., 3., 10.})
         for (double coupling : {0., 0.1, 0.5, 1., 5.})
            for (double scale : {0.01, 0.05, 0.1, 0.2, 0.5, 1., 2., 10., 50., 100.}) {
               Quadratic fcn;
               fcn.up = up;
               fcn.coupling = coupling;
               MnUserParameterState state;
               for (unsigned int i = 0; i < dims; ++i) {
                  const auto name = "p" + std::to_string(i);
                  const double center = 0.1 * (i + 1);
                  fcn.center.push_back(center);
                  fcn.weight.push_back(scale * (i + 1));
                  state.Add(name, center + batch * 0.15, 0.1);
                  if ((fits + i) % 4 == 0)
                     state.SetLimits(name, center - 1., center + 1.);
                  if ((fits + i) % 4 == 1)
                     state.SetLowerLimit(name, center - 1.);
                  if (i > 0 && (fits + i) % 7 == 0)
                     state.Fix(name);
               }
               if (fits % 2 == 1) {
                  auto min = MnMigrad(fcn, state)();
                  if (min.IsValid()) {
                     state = min.UserState();
                     ++postFitStates;
                  }
               }

               for (unsigned int repeat = 0; repeat < 2; ++repeat) {
                  ++analyses;
                  const auto before = fcn.objectiveCalls;
                  const auto beforeHessian = fcn.hessianCalls;
                  const auto result = MnHesse{}(fcn, state);
                  const auto evaluated = fcn.objectiveCalls - before;
                  const auto reported = result.NFcn() - state.NFcn();
                  reportsCorrect += evaluated == reported;
                  withCovariance += result.HasCovariance();
                  evaluatedCalls += evaluated;
                  reportedCalls += reported;
                  evaluatedHessians += fcn.hessianCalls - beforeHessian;
                  std::cout << fits << ' ' << repeat << ' ' << evaluated << ' ' << fcn.hessianCalls - beforeHessian;
                  PrintState(result);
                  std::cout << '\n';
                  state = result;
               }
               ++fits;
            }
   std::cerr << "batch " << batch << " cases " << fits << " postfit states " << postFitStates
             << " analyses " << analyses << " with covariance " << withCovariance << " count matches " << reportsCorrect
             << " objective calls " << evaluatedCalls << " reported " << reportedCalls
             << " Hessian calls " << evaluatedHessians << '\n';
}
