#include "MPIProcess.h"

#include <mpi.h>

#include <iostream>

namespace {

using ROOT::Minuit2::MnAlgebraicSymMatrix;
using ROOT::Minuit2::MnAlgebraicVector;
using ROOT::Minuit2::MPIProcess;

bool CheckVector(MPIProcess &process, unsigned n, double offset)
{
   MnAlgebraicVector vector(n);
   for (unsigned i = 0; i < n; ++i)
      vector(i) = -1.;
   for (unsigned i = process.StartElementIndex(); i < process.EndElementIndex(); ++i)
      vector(i) = offset + i;
   process.SyncVector(vector);
   for (unsigned i = 0; i < n; ++i)
      if (vector(i) != offset + i)
         return false;
   return true;
}

bool CheckMatrix(unsigned n)
{
   MPIProcess process(n * (n - 1) / 2, 0);
   MnAlgebraicSymMatrix matrix(n);
   const unsigned begin = process.StartElementIndex();
   const unsigned end = process.EndElementIndex();
   unsigned index = 0;
   for (unsigned i = 0; i < n; ++i) {
      matrix(i, i) = -1. - i;
      for (unsigned j = i + 1; j < n; ++j, ++index)
         matrix(i, j) = begin <= index && index < end ? static_cast<double>(100 * i + j) : -1.;
   }
   process.SyncSymMatrixOffDiagonal(matrix);
   for (unsigned i = 0; i < n; ++i) {
      if (matrix(i, i) != -1. - i)
         return false;
      for (unsigned j = i + 1; j < n; ++j)
         if (matrix(i, j) != 100 * i + j)
            return false;
   }
   return true;
}

bool CheckTopology(int rank)
{
   if (!MPIProcess::SetCartDimension(2, 2))
      return false;
   bool ok = true;
   {
      MPIProcess outer(3, 0);
      ok &= outer.GetMPISize() == 2 && outer.GetMPIRank() == static_cast<unsigned>(rank / 2);
      ok &= CheckVector(outer, 3, 100. * (rank % 2));
      {
         MPIProcess inner(3, 1);
         ok &= inner.GetMPISize() == 2 && inner.GetMPIRank() == static_cast<unsigned>(rank % 2);
         ok &= CheckVector(inner, 3, 100. * (rank / 2));
         const double sub = rank;
         double total = 0.;
         inner.SumReduce(sub, total);
         ok &= total == (rank < 2 ? 1. : 5.);
      }
      ok &= CheckVector(outer, 3, 100. * (rank % 2));
   }
   ok &= MPIProcess::SetCartDimension(4, 1);
   MPIProcess world(3, 0);
   ok &= world.GetMPISize() == 4 && world.GetMPIRank() == static_cast<unsigned>(rank);
   ok &= CheckVector(world, 3, 0.);
   return ok;
}

} // namespace

int main(int argc, char **argv)
{
   MPI_Init(&argc, &argv);
   int rank, size;
   MPI_Comm_rank(MPI_COMM_WORLD, &rank);
   MPI_Comm_size(MPI_COMM_WORLD, &size);
   bool ok = true;
   for (unsigned n = 0; n <= 24; ++n) {
      MPIProcess vectorProcess(n, 0);
      ok &= CheckVector(vectorProcess, n, 0.);
   }
   for (unsigned n = 1; n <= 24; ++n)
      ok &= CheckMatrix(n);
   if (size == 4)
      ok &= CheckTopology(rank);
   int passed = ok;
   MPI_Allreduce(MPI_IN_PLACE, &passed, 1, MPI_INT, MPI_MIN, MPI_COMM_WORLD);
   if (rank == 0)
      std::cout << "Ranks " << size << ", vector and matrix partitions " << (passed ? "pass" : "fail") << '\n';
   MPI_Finalize();
   return passed ? 0 : 1;
}
