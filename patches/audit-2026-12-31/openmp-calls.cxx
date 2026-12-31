#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/GradientCalculator.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnUserParameters.h>

#include <omp.h>
#include <atomic>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;

class Quadratic : public FCNBase {
public:
   Quadratic(std::vector<double> center, std::vector<double> curvature)
      : fCenter(std::move(center)), fCurvature(std::move(curvature))
   {
   }

   double operator()(const std::vector<double> &x) const override
   {
      fCalls.fetch_add(1, std::memory_order_relaxed);
      if (omp_in_parallel())
         fParallelCalls.fetch_add(1, std::memory_order_relaxed);
      double value = 0;
      for (std::size_t i = 0; i < x.size(); ++i) {
         double dx = x[i] - fCenter[i];
         value += fCurvature[i] * dx * dx;
      }
      return value;
   }

   double Up() const override { return 1; }

   int Calls() const { return fCalls.load(std::memory_order_relaxed); }
   int ParallelCalls() const { return fParallelCalls.load(std::memory_order_relaxed); }

private:
   const std::vector<double> fCenter;
   const std::vector<double> fCurvature;
   mutable std::atomic<int> fCalls{0};
   mutable std::atomic<int> fParallelCalls{0};
};

int main()
{
   omp_set_dynamic(0);
   omp_set_num_threads(4);
   MnPrint::SetGlobalLevel(-1);
   std::mt19937_64 random(48229);
   std::uniform_real_distribution<double> uniform(0, 1);
   std::cout << std::setprecision(std::numeric_limits<double>::max_digits10);
   std::cout << "fit,valid,fval,edm,actual,recorded,parallel_calls\n";
   for (int i = 0; i < 300; ++i) {
      const int dim = 4 + 4 * (i % 7);
      std::vector<double> center;
      std::vector<double> curvature;
      MnUserParameters parameters;
      for (int j = 0; j < dim; ++j) {
         center.push_back(uniform(random) - 0.5);
         curvature.push_back(0.1 + 10 * uniform(random));
         parameters.Add("x" + std::to_string(j), 4 * (uniform(random) - 0.5), 0.4);
      }
      Quadratic fcn(std::move(center), std::move(curvature));
      GradientCalculator::SetParallelOMP(true);
      const FunctionMinimum result = MnMigrad(fcn, parameters, MnStrategy(i % 3))();
      std::cout << i << ',' << result.IsValid() << ',' << result.Fval() << ',' << result.Edm() << ',' << fcn.Calls()
                << ',' << result.NFcn() << ',' << fcn.ParallelCalls() << '\n';
   }
}
