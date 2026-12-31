# Can 15 matching workloads miss a missing derivative?

Yes. The [minuit2-rs 0.7.1 workloads](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/verification/workloads/root_minuit2_v6_36_08.json) pass with either C++ version below. One extra evaluation of a quadratic shows what changed.

From the repository root, run

```sh
checks/parity/run.sh
```

This uses Bash, curl, tar, shasum, CMake, a C++17 compiler, Cargo with Rust 1.86 or later and Python 3.10 or later. [The script](run.sh) downloads and verifies three pinned archives in a temporary directory under `$MINUIT_CHECKS_DATA/tasks` (default `~/data/minuit-checks/tasks`). It compiles the upstream [C++ runner](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/tools/ref_runner_cpp/main.cpp) against each standalone library, then runs the upstream [Rust runner](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/bin/ref_compare_runner.rs) and [comparison script](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/scripts/compare_ref_vs_rust.py) with their original tolerances. It checks every CSV status because that script can exit successfully with failing rows. Reports stay in the temporary source tree and are removed on exit.

Arguments after the script name are optional patch files applied in order to the temporary Rust tree. For example, run `checks/parity/run.sh patches/minuit2-rs/minos/bounded.patch` to check the [bounded MINOS proposal](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/minuit2-rs/minos).

## One point with an exact answer

Take `F(x) = (x − 3)²` on [−1, 1]. The sine transform is simply `x = sin(t)`. At x = 1/2, t = π/6. The curvature with respect to the internal coordinate t is

```text
d²F/dt² = F″(x) (dx/dt)² + F′(x) d²x/dt²
        = 2 × 3/4         + (−5) × (−1/2)
        = 1.5             + 2.5 = 4.
```

At a stationary point with F′(x) = 0 the second term vanishes. Testing away from such a point makes the omission visible without taking a single optimization step. G2 is the diagonal of the Hessian. [The C++ probe](curvature.cpp) calls both derivative paths. [The Rust probe](curvature.rs) requests only G2.

| Pinned source | G2 | Full Hessian entry | Standard workloads vs Rust |
|---|---:|---:|---:|
| [GooFit 6.40.02](https://github.com/GooFit/Minuit2/blob/c0c6a26a6510f52b887af7965762b31302930e2c/src/AnalyticalGradientCalculator.cxx) | 1.5 | 1.5 | 15 passed |
| [GooFit 6.42.00](https://github.com/GooFit/Minuit2/blob/035820a70b41c3e29dafa1ea564b884b56ef0599/src/AnalyticalGradientCalculator.cxx) | 4 | 4 | 15 passed |
| [minuit2-rs 0.7.1](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/gradient/analytical.rs) | 4 | — | reference for this table |

The recorded results are from macOS arm64. The old 1.5 is an expected historical discrepancy. A change to the pinned behavior or any workload warning fails the replay. The Rust [boundary fit regression](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/tests/bounded_analytic_curvature.rs) already tests the optimizer. This calculation complements it by isolating the transformation. An upstream reference update could add this one point alongside the [maintainer’s planned 6.42 comparison](https://github.com/machine-made/minuit2-rs/pull/53#discussion_r4918895120). These runs leave the stored ROOT 6.36.08 reference untouched.

## Why can zero match while all 15 pass?

Run `checks/parity/reports.sh` with Git, Bash, Python 3.10+ and Cargo. This separate replay uses the stored C++ responses. It needs no C++ build and runs entirely in a temporary directory.

- [#67](https://github.com/machine-made/minuit2-rs/issues/67) asks whether Rust emits exactly its old Rust JSON. On the pinned 0.7.1 source, 0 of 15 match. For example, the new output includes keys for points and contours. Changing the set of fields alone breaks equality. Float formatting and platform differences also matter for a baseline refresh.
- [#69](https://github.com/machine-made/minuit2-rs/pull/69) concerns where reports can be written. The same Rust runner passes all 15 comparisons against the stored C++ reference within tolerance. The original CLI writes the results and then raises `ValueError` when displaying an external path. Substituting just [the revised CLI](https://github.com/machine-made/minuit2-rs/blob/96956e3efb088fdabf6925ba6ff3f4fed225d123/scripts/compare_ref_vs_rust.py) prints the paths successfully. The replay compares both complete output directories byte for byte.
