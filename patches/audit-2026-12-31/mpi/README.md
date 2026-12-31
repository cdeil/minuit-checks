# Minuit2 MPI audit

The optional standalone MPI build aborts on small derivative batches and can hang at a function-call limit. Three patches cover idle ranks, call accounting, and current MPI implementations. They are ordered against ROOT `5a24534344ecfc010308504c07caa97495aa58d6`.

| Patch | Change | Evidence |
|---|---|---|
| [Allow idle ranks](allow-idle-ranks.patch) | Ranks with zero jobs participate in in-place gathers. All ranks skip a gather when there are no elements. | The baseline aborts for one-variable HESSE even with one rank. Two ranks also abort for one-variable MIGRAD and for two-variable HESSE. With the patch, these cases return the expected fit or covariance and the legacy MPI standalone suite goes from 9/14 to 14/14 CTests. |
| [Count calls across ranks](global-call-counts.patch) | Sum each distributed batch's call-count increment on its communicator. Each rank keeps the count accumulated before the batch, including replicated evaluations. | Two baseline ranks disagree about the call limit and can enter different collectives. The new seed test reports 3 and 5 calls against the baseline MPI library and 7 on each rank against the patched library. |
| [Use the MPI C API](modern-mpi.patch) | Use MPI C calls from C++ and retain CMake's `MPI::MPI_CXX` target for the C++ compiler. | Baseline configuration succeeds on MPICH 4.3.2 and then compilation fails on the `MPI::` namespace. The stack builds and runs on MPICH. The numerical fixes can be reviewed and used with the legacy bindings first. |

## Reproduced behavior

Both ranks receive the same input and budget in these cases. [Seed-0 quadratic fixture](mpi-fit.cxx)

| Two-rank operation | Legacy MPI `NFcn` across ranks | Patched `NFcn` across ranks | One-rank `NFcn` |
|---|---|---|---|
| MIGRAD, three parameters, default budget | 12 and 20 | 28 and 28 | 28 |
| HESSE, three parameters, default budget | 15 and 22 | 29 and 29 | 29 |
| MINOS, four parameters, default budget | 16 and 28 | 40 and 40 | 40 |
| MIGRAD, three parameters, budget 6 | Rank 0 returns at 9, job times out | Both return at 13 with the call-limit flag | 13 |
| HESSE, three parameters, budget 13 | Rank 0 returns at 14, job times out | Both return at 16 with covariance status 0 | 16 |

MIGRAD and HESSE check budgets at points between batches, so they can perform more evaluations than the specified limit. Matching the one-rank checks fixes the hang. The standalone HESSE state can remain valid with covariance status 0 after the budget is exhausted.

Every rank in the fit communicator must use the same inputs, including the call limit, and evaluate the same deterministic objective. The `unequal-budget` control gives rank 0 a limit of 1 and the other rank the default limit. The patched MPI job still times out under that unsupported input.

## Numerical and test comparisons

The grid has 960 fits spanning dimensions 1 to 10, strategies 0 to 2, dense and sparse couplings, and 16 deterministic seeds. Half of the objectives add separable quartic terms. The budget grid changes the call limit for each case.

- Baseline Open MPI 4.1.8 could run 768 regular cases at two ranks and 672 at four ranks within the supported dimension range. Across ranks, `NFcn` disagreed in 642 and 637 of those cases, respectively. At each rank count, the patched Open MPI library preserved the validity, call-limit flag, covariance status, objective value, EDM, maximum distance to the known optimum, and maximum Hessian error for every case.
- With the stack applied, each rank reported the same `NFcn`, status, fitted parameters, and covariance on all 960 regular and 960 tight-budget cases at one, two, and four ranks. All 960 regular cases were valid. The budget grid had 45 valid fits and 915 that hit the call limit at each rank count. The one-rank and four-rank MPICH runs reported identical counts and status. The largest objective difference was `3.35e-13` on the regular grid. The largest EDM difference was `2.83e-10` on the budget grid.
- The [partition oracle](mpi-partitions.cxx) checks vector lengths 0 to 24 and off-diagonal matrix partitions for dimensions 1 to 24 against distinct known entries. MPICH passed at one, two, four, and eight ranks, including a nested 2×2 communicator check at four ranks. The first patch also passed this oracle on Open MPI at one, two, and four ranks.
- Removing the call-count reduction at any one of the three derivative sites made the probe fail again. At two ranks, the resulting counts were 12 and 20 without the numerical gradient reduction, 25 and 27 without the HESSE gradient refinement reduction, and 27 and 28 without the mixed-derivative reduction.

| Build | Standalone CTests | Unit tests per rank |
|---|---:|---:|
| Linux x86-64, Open MPI 4.1.8, GCC 16.2.1 Release, idle ranks and call counts | 14/14 | 32/32 at 1, 2 and 4 ranks |
| Linux x86-64, MPICH 4.3.2, GCC 16.2.1 Release, full stack | 14/14 | 32/32 at 1, 2 and 4 ranks |
| Linux x86-64, MPICH 4.3.2, Clang 23.1.5 Debug with assertions and AddressSanitizer, full stack | 14/14 | 32/32 at 1, 2 and 4 ranks |
| Linux x86-64, GCC 16.2.1 Release, MPI disabled, full stack | 14/14 | 32/32 |
| macOS arm64, Apple Clang 21.0.0 Release, MPI disabled, full stack | 14/14 | 32/32 |
| macOS arm64, Open MPI 4.1.8, Apple Clang 21 Release, idle ranks and call counts | 14/14 | 32/32 at 1, 2 and 4 ranks |
| macOS arm64, Open MPI 4.1.8, Apple Clang 21 Release and Debug with assertions and AddressSanitizer, full stack | 14/14 each | 32/32 at 1, 2 and 4 ranks |
| macOS arm64, Open MPI 4.1.8 and OpenMP, Apple Clang 21 Release | 14/14 | 33/33 at 1, 2 and 4 ranks |
| Linux x86-64, MPICH 5.0.3 and OpenMP, GCC 16.2 Release | 14/14 | 33/33 at 1, 2 and 4 ranks |

The sanitizer runs disabled leak detection for the MPI runtime. These are standalone builds. The integrated ROOT and RooFit runs tested the default serial configuration. An integrated ROOT build with MPI enabled remains untested.

The macOS replay linked the two regression tests against the reference MPI library. One-variable HESSE aborted even at one rank. At two ranks the seed evaluation test failed on its count. The original CTest suite passed 9 of 14. In the supported two- and four-rank subsets, the unmodified library had the same 642 and 637 count disagreements as on Linux. No previously valid fit was lost.

The combined build includes the [OpenMP repair](../parallel.md). Each [grid replay](check_grid.py) checked identical counts, validity, covariance status and call-limit flags between rank counts. Among the 960 ordinary fits, moving from one to four ranks changed up to two rows of floating-point results on each machine. Absolute objective differences reached 4.72e-14 on macOS and 3.36e-13 on Linux. On the 960 cases with tight budgets, 45 remained valid and 915 hit the limit on each machine. The largest EDM differences were 5.30e-10 and 2.83e-10. Physical callback counts can differ by rank because a subset of evaluations is replicated. The reported count should equal the cost of the same single-rank algorithm. The grid exercises the MPI path with OpenMP compiled in. A separate unit test enables the threaded gradient explicitly.

## Reproduce

Put the selected MPI provider's `mpicxx` and `mpiexec` on `PATH` and its shared libraries on the loader path. The `legacy`, `idle` and `count` stages need a provider built with the old C++ bindings. The `modern` stage works with MPICH 4.3.2. The `serial` stage builds the stack with MPI disabled. The `hybrid` stage adds the OpenMP patch and requires an OpenMP compiler and runtime. On macOS, make GNU `timeout` or `gtimeout` available.

```bash
bash verify.sh /path/to/root /path/to/googletest modern
bash verify.sh /path/to/root /path/to/googletest hybrid
BUILD_TYPE=Debug SANITIZE=address CXX=clang++ \
  bash verify.sh /path/to/root /path/to/googletest modern
```

The script prints the output directory and stores all builds and logs there. It accepts a tar archive of the relevant ROOT source directories as the first argument, as an alternative to a checkout. For a test with a specific rank count, set `RANKS` to a space-separated list. The MPI and GoogleTest executables link to the installed Minuit2 package built during the run.

The following cases work with each MPI stage's `check/mpi-fit` executable. Set `run` to the directory printed by the script. On the baseline the first case aborts, and the next two time out after rank 0 returns.

```bash
timeout 8s mpiexec -n 1 "$run/check/mpi-fit" hesse 1 0 1 0 0 0
MPI_AUDIT_TRACE=1 timeout 8s mpiexec -n 2 "$run/check/mpi-fit" migrad 3 6 0 0 0 0
MPI_AUDIT_TRACE=1 timeout 8s mpiexec -n 2 "$run/check/mpi-fit" hesse 3 13 1 0 0 0
python3 check_grid.py "$run"
python3 compare.py "$run/grid-1.csv" "$run/grid-4.csv"
python3 compare.py "$run/budget-grid-1.csv" "$run/budget-grid-4.csv"
```

To compare the supported subset of the legacy grid, add a minimum dimension of 3 at two ranks or 4 at four ranks. The legacy grid returns exit code 1 when ranks disagree. Pass the resulting CSV and the corresponding patched grid CSV to `compare.py`.

To link the new regression tests to the baseline library, set `TEST_SOURCE` to `source/math/minuit2/test/testMinuit2.cxx` in a patched run's output directory, then run `verify.sh` with the `legacy` stage. Use `GTEST_FILTER=Minuit2.HessianWithOneFreeParameter RANKS=1` for the abort and `GTEST_FILTER=Minuit2.MigradCountsDistributedSeedEvaluations RANKS=2` for the seed count.
