#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnSimplex.h>
#include <Minuit2/MnUserParameters.h>

#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <utility>
#include <vector>

using namespace ROOT::Minuit2;

class Quadratic : public FCNBase {
public:
   Quadratic(std::vector<double> center, std::vector<double> curvature, std::vector<double> coupling, double offset)
      : fCenter(std::move(center)), fCurvature(std::move(curvature)), fCoupling(std::move(coupling)), fOffset(offset)
   {
   }

   double operator()(const std::vector<double> &x) const override
   {
      double value = fOffset;
      double coupled = 0;
      for (std::size_t j = 0; j < x.size(); ++j) {
         double dx = x[j] - fCenter[j];
         value += fCurvature[j] * dx * dx;
         coupled += fCoupling[j] * dx;
      }
      return value + coupled * coupled;
   }

   double Up() const override { return 1; }

private:
   const std::vector<double> fCenter;
   const std::vector<double> fCurvature;
   const std::vector<double> fCoupling;
   double fOffset;
};

int main(int argc, char **argv)
{
   const double simplexTolerance = argc == 2 ? std::stod(argv[1]) : 0.1;
   MnPrint::SetGlobalLevel(-1);
   std::mt19937_64 random(923172);
   std::uniform_real_distribution<double> uniform(0, 1);
   std::cout << std::setprecision(std::numeric_limits<double>::max_digits10);
   std::cout << "algorithm,fit,dim,valid,fval,excess,edm,recorded,limit,covstatus,values_and_errors\n";
   for (int i = 0; i < 720; ++i) {
      const int dim = (i / 60) + 1;
      const double offset = i % 2 == 0 ? 0. : 17.;
      std::vector<double> center;
      std::vector<double> curvature;
      std::vector<double> coupling;
      MnUserParameters parameters;
      for (int j = 0; j < dim; ++j) {
         center.push_back(uniform(random) - 0.5);
         const double start = 2 * uniform(random) - 1;
         const double step = 0.1 + 0.5 * uniform(random);
         curvature.push_back(std::pow(10., 4 * (uniform(random) - 0.5)));
         coupling.push_back(2 * uniform(random) - 1);
         std::string name = "x" + std::to_string(j);
         parameters.Add(name, start, step);
         if ((i + j) % 4 == 1)
            parameters.SetLimits(j, -1.5, 1.5);
         else if ((i + j) % 4 == 2)
            parameters.SetLowerLimit(j, -1.5);
         else if ((i + j) % 4 == 3)
            parameters.SetUpperLimit(j, 1.5);
         if (i % 5 == 0 && j == 1) {
            parameters.SetValue(j, center.back());
            parameters.Fix(j);
         }
      }

      Quadratic fcn(std::move(center), std::move(curvature), std::move(coupling), offset);
      const FunctionMinimum simplex = MnSimplex(fcn, parameters, MnStrategy(i % 3))(0, simplexTolerance);
      const FunctionMinimum migrad = MnMigrad(fcn, parameters, MnStrategy(i % 3))();
      for (const auto &fit : {std::pair{"simplex", simplex}, std::pair{"migrad", migrad}}) {
         const auto &result = fit.second;
         const auto &state = result.UserState();
         std::cout << fit.first << ',' << i << ',' << dim << ',' << result.IsValid() << ',' << result.Fval() << ','
                   << result.Fval() - offset << ',' << result.Edm() << ',' << result.NFcn() << ','
                   << result.HasReachedCallLimit() << ',' << state.CovarianceStatus();
         for (int j = 0; j < dim; ++j)
            std::cout << ',' << state.Value(j) << ',' << state.Error(j);
         std::cout << '\n';
      }
   }
}
