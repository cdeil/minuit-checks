#include <Math/Functor.h>
#include <Minuit2/Minuit2Minimizer.h>

#include <cmath>
#include <cstdio>
#include <string>

int main(int argc, char **argv)
{
   constexpr unsigned int dimension = 260;
   const unsigned int budget = argc > 1 ? static_cast<unsigned int>(std::stoul(argv[1])) : 500 * dimension;
   unsigned int calls = 0;
   ROOT::Math::Functor fcn(
      [&](const double *x) {
         ++calls;
         double value = 0.;
         for (unsigned int i = 0; i < dimension; ++i)
            value += x[i] * x[i] + (i ? 0.125 * x[i] * x[i - 1] : 0.);
         return value;
      },
      dimension);
   ROOT::Minuit2::Minuit2Minimizer min;
   min.SetFunction(fcn);
   for (unsigned int i = 0; i < dimension; ++i)
      min.SetVariable(i, "x" + std::to_string(i), 0., 0.1);
   min.SetStrategy(3);
   min.SetMaxFunctionCalls(budget);
   min.SetPrintLevel(-1);
   const bool valid = min.Hesse();
   std::printf("budget %u calls %u reported %u valid %d status %d covariance %d diag %.9f offdiag %.9f\n", budget,
               calls, min.NCalls(), valid, min.Status(), min.CovMatrixStatus(), min.CovMatrix(0, 0), min.CovMatrix(0, 1));
}
