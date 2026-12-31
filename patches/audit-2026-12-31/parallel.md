# Counting calls in parallel Minuit2 fits

A thread and a process need different accounting. OpenMP workers increment the same counter. MPI ranks keep their own counters and need to agree on a budget before starting the next distributed operation. The [MPI measurements](mpi/README.md) include a two-rank fit that fails to return with the original library.

## OpenMP

[Patch](openmp-call-count.patch) · [Callback counter](openmp-calls.cxx) · [Comparison](openmp.py) · [Build and run](openmp.sh)

The standalone build with `minuit2_omp=ON` lacks the definition of `GradientCalculator::SetParallelOMP`. The script first verifies the link failure. Adding the existing `GradientCalculator.cxx` to the link enables the original parallel gradient for comparison. Concurrent function evaluations then lose increments of the Minuit call counter. The patch adds the source to the standalone target and uses OpenMP atomic updates at both increment sites. It leaves the serial implementation unchanged.

Each replay fits 300 positive quadratics with 4, 8, …, 28 parameters, fixed seed 48229, strategies 0 to 2 and four threads. An atomic counter inside the objective measures actual calls. A separate counter verifies that each fit made calls in a parallel region. The runs below are repeated measurements of the same cases. The size of the discrepancy depends on scheduling.

| Release build | Baseline fits with incorrect counts, three runs | Largest undercount in one fit | Patched fits with incorrect counts |
|---|---:|---:|---:|
| macOS arm64, Apple Clang 21 | 238, 228, 243 | 29 | 0, 0, 0 |
| Linux x86-64, GCC 16.2 | 276, 276, 291 | 64 | 0, 0, 0 |

All fits returned valid. On each machine, the objective, EDM and observed number of evaluations matched the first unpatched run exactly in every replay. The case generator need not give the same floating-point inputs on different standard libraries. This fixed-budget comparison leaves the ordinary default limit well above the number of calls needed. Correcting a counter close to a limit can change when a fit stops.

The new unit test needs the missing switch, then detects lost calls on the original code. A single run can escape the race. On both machines the patched build passed the 14 standalone CTests in Release and 31 gtests each in Release and Debug with assertions and AddressSanitizer. Leak detection was disabled in the parallel checks. The [serial validation](../root/validation-1231/README.md) reports leaks separately. The [combined MPI and OpenMP build](mpi/README.md#numerical-and-test-comparisons) also passed. These checks cover separate deterministic objectives designed to be callable from multiple threads. They do not establish thread safety of user code.

## Replay

Start in a fresh [validation directory](../root/validation-1231/README.md) after `check.sh base`. Run `bash "$scripts/../../audit-2026-12-31/openmp.sh"` with `scripts` set to the absolute directory holding `check.sh`. On macOS, install libomp and set `LIBOMP_PREFIX` if it is outside the Homebrew default. Results stay under `parallel/`. The two configurations use matching GoogleTest builds for Release and Debug.
