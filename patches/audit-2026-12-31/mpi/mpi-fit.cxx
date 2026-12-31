#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPrint.h>

#include <mpi.h>

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <vector>

namespace {

using namespace ROOT::Minuit2;

struct Bowl : FCNBase {
   Bowl(unsigned n, unsigned seed, bool sparse, bool nonlinear)
      : fSparse(sparse), fNonlinear(nonlinear), fCenter(n), fWeight(n), fCoupling(n), fStart(n), fStep(n)
   {
      std::mt19937 engine(seed);
      auto draw = [&]() { return (engine() % 1001) / 1000.; };
      for (unsigned i = 0; i < n; ++i) {
         fCenter[i] = 2. * draw() - 1.;
         fWeight[i] = 0.6 + 4. * draw();
         fCoupling[i] = (2. * draw() - 1.);
         fStart[i] = fCenter[i] + 4. * draw() - 2.;
         fStep[i] = 0.12 + 0.5 * draw();
      }
   }

   double operator()(const std::vector<double> &x) const override
   {
      ++fCalls;
      double sum = 0.;
      double coupling[2]{};
      for (unsigned i = 0; i < x.size(); ++i) {
         const double dx = x[i] - fCenter[i];
         const double dx2 = dx * dx;
         sum += fWeight[i] * dx2;
         if (fNonlinear)
            sum += 0.1 * (i + 1.) * dx2 * dx2;
         coupling[fSparse ? i % 2 : 0] += fCoupling[i] * dx;
      }
      return sum + 0.8 * (coupling[0] * coupling[0] + coupling[1] * coupling[1]);
   }

   double Up() const override { return 1.; }

   bool SecondDerivativeAlwaysVanishes(unsigned i, unsigned j) const override
   {
      return fSparse && i % 2 != j % 2;
   }

   double HessianAt(const std::vector<double> &x, unsigned i, unsigned j) const
   {
      double value = SecondDerivativeAlwaysVanishes(i, j) ? 0. : 1.6 * fCoupling[i] * fCoupling[j];
      if (i == j) {
         value += 2. * fWeight[i];
         if (fNonlinear)
            value += 1.2 * (i + 1.) * (x[i] - fCenter[i]) * (x[i] - fCenter[i]);
      }
      return value;
   }

   double HessianError(const MnUserParameterState &state) const
   {
      if (!state.HasCovariance())
         return -1.;
      // MnUserParameterState::Hessian() is the inverse of the user
      // covariance, which is 2 * Up times the inverse FCN Hessian.
      const auto hessian = state.Hessian();
      const auto values = state.Params();
      double error = 0.;
      for (unsigned i = 0; i < values.size(); ++i)
         for (unsigned j = i; j < values.size(); ++j)
            error = std::max(error, std::abs(2. * Up() * hessian(i, j) - HessianAt(values, i, j)));
      return error;
   }

   bool fSparse;
   bool fNonlinear;
   std::vector<double> fCenter, fWeight, fCoupling, fStart, fStep;
   mutable int fCalls = 0;
};

struct Result {
   double fval, edm, distance, hessianError;
   int valid, callLimit, covariance, calls, physical;
   std::vector<double> stateValues;
};

std::vector<double> StateValues(const MnUserParameterState &state)
{
   auto values = state.Params();
   const auto n = values.size();
   for (unsigned j = 0; j < n; ++j)
      for (unsigned i = 0; i <= j; ++i)
         values.push_back(state.HasCovariance() ? state.Covariance()(i, j) : 0.);
   return values;
}

Result Run(const std::string &operation, unsigned n, unsigned maxCalls, unsigned strategy, unsigned seed,
           bool sparse, bool nonlinear)
{
   Bowl fcn(n, seed, sparse, nonlinear);
   const auto state = MnUserParameterState(fcn.fStart, fcn.fStep);
   if (operation == "hesse") {
      const auto result = MnHesse(strategy)(fcn, state, maxCalls);
      return {result.Fval(), result.Edm(), 0., fcn.HessianError(result), result.IsValid(), -1,
              result.CovarianceStatus(), static_cast<int>(result.NFcn()), fcn.fCalls, StateValues(result)};
   }
   MnMigrad migrad(fcn, state, MnStrategy{strategy});
   const auto min = migrad(operation == "profile" ? 0 : maxCalls);
   if (operation == "profile") {
      fcn.fCalls = 0;
      const auto error = MnMinos(fcn, min, strategy).Minos(0, maxCalls);
      return {error.Lower(), error.Upper(), 0., 0., error.IsValid(), error.AtLowerMaxFcn() || error.AtUpperMaxFcn(),
              min.UserState().CovarianceStatus(), static_cast<int>(error.NFcn()), fcn.fCalls,
              StateValues(min.UserState())};
   }
   const auto &result = min.UserState();
   double distance = 0.;
   for (unsigned i = 0; i < n; ++i)
      distance = std::max(distance, std::abs(result.Value(i) - fcn.fCenter[i]));
   return {min.Fval(), min.Edm(), distance, fcn.HessianError(result), min.IsValid(), min.HasReachedCallLimit(),
           result.CovarianceStatus(), min.NFcn(), fcn.fCalls, StateValues(result)};
}

bool Print(const std::string &operation, unsigned n, unsigned maxCalls, unsigned strategy, unsigned seed,
           bool sparse, bool nonlinear, int rank, int size)
{
   const auto result = Run(operation, n, maxCalls, strategy, seed, sparse, nonlinear);
   if (std::getenv("MPI_AUDIT_TRACE")) {
      std::ostringstream trace;
      trace << "Rank " << rank << " returned from " << operation << " at NFcn " << result.calls << '\n';
      std::cerr << trace.str();
   }
   int stats[] = {result.valid, result.callLimit, result.covariance, result.calls, result.physical};
   std::vector<double> values{result.fval, result.edm, result.distance, result.hessianError};
   values.insert(values.end(), result.stateValues.begin(), result.stateValues.end());
   if (rank == 0) {
      std::cout << operation << ',' << n << ',' << maxCalls << ',' << strategy << ',' << seed << ','
                << sparse << ',' << nonlinear;
   }
   int low[5], high[5];
   std::vector<double> lowValues(values.size()), highValues(values.size());
   MPI_Allreduce(stats, low, 5, MPI_INT, MPI_MIN, MPI_COMM_WORLD);
   MPI_Allreduce(stats, high, 5, MPI_INT, MPI_MAX, MPI_COMM_WORLD);
   MPI_Allreduce(values.data(), lowValues.data(), static_cast<int>(values.size()), MPI_DOUBLE, MPI_MIN, MPI_COMM_WORLD);
   MPI_Allreduce(values.data(), highValues.data(), static_cast<int>(values.size()), MPI_DOUBLE, MPI_MAX, MPI_COMM_WORLD);
   const bool equal = std::equal(low, low + 4, high) && lowValues == highValues;
   if (rank == 0) {
      std::cout << ',' << result.fval << ',' << result.edm << ',' << result.distance << ',' << result.hessianError;
      for (int stat : stats)
         std::cout << ',' << stat;
      std::cout << ',' << low[4] << ',' << high[4] << ',' << low[3] << ',' << high[3] << ','
                << size << ',' << equal << '\n';
   }
   return equal;
}

} // namespace

int main(int argc, char **argv)
{
   if (argc < 2) {
      std::cerr << "Usage: mpi-fit {grid|budget-grid} [minimum dimension]\n"
                   "       mpi-fit {migrad|hesse|profile|unequal-budget} dimension maxCalls strategy seed sparse nonlinear\n";
      return 2;
   }
   const std::string operation = argv[1];
   const bool grid = operation == "grid" || operation == "budget-grid";
   const bool fit = operation == "migrad" || operation == "hesse" || operation == "profile" ||
                    operation == "unequal-budget";
   if (!(grid && argc <= 3) && !(fit && argc == 8))
      return 2;

   MPI_Init(&argc, &argv);
   int rank, size;
   MPI_Comm_rank(MPI_COMM_WORLD, &rank);
   MPI_Comm_size(MPI_COMM_WORLD, &size);
   MnPrint::SetGlobalLevel(-1);
   if (rank == 0) {
      std::cout << "operation,n,maxcalls,strategy,seed,sparse,nonlinear,fval,edm,distance,hesse_error,"
                   "valid,call_limit,covariance,nfcn,physical,physical_low,physical_high,nfcn_low,nfcn_high,"
                   "ranks,equal\n";
      std::cout << std::setprecision(17);
   }
   bool allEqual = true;
   if (grid) {
      const unsigned lower = argc == 3 ? std::stoul(argv[2]) : 1;
      const bool budget = operation == "budget-grid";
      for (unsigned n = lower; n <= 10; ++n)
         for (unsigned strategy = 0; strategy <= 2; ++strategy)
            for (unsigned seed = 0; seed < 16; ++seed)
               for (bool sparse : {false, true})
                  allEqual &= Print("migrad", n, budget ? (1 + seed) * (1 + n / 2) : 0,
                                    strategy, seed, sparse, seed % 2, rank, size);
   } else {
      unsigned maxCalls = std::stoul(argv[3]);
      if (operation == "unequal-budget" && rank != 0)
         maxCalls = 0;
      allEqual = Print(operation, std::stoul(argv[2]), maxCalls, std::stoul(argv[4]), std::stoul(argv[5]),
                       std::stoul(argv[6]) != 0, std::stoul(argv[7]) != 0, rank, size);
   }
   MPI_Finalize();
   return allEqual ? 0 : 1;
}
