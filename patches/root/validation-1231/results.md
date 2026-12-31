# Validation records for the Minuit2 audit

[Exact sources](catalog.tsv) · [Test counts](tests.tsv) · [Fit comparisons](numerics.tsv) · [Build and replay](README.md) · [Numerical decisions](../../audit-2026-12-31/README.md)

The catalog contains 86 cumulative diffs from [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6). It includes alternatives, superseded designs and deliberately unsuccessful experiments. Applying a single row to the reference reconstructs the complete source tree for that experiment. The [tree check](catalog.py) verifies the patch digest and resulting Git tree.

The full ROOT comparison covers all 86 catalog entries on macOS and 85 on Linux. No compared test changed its outcome. The one missing Linux result is the superseded `migrad-only` test, which did not compile. Its replacement `outer-machine-limit` is included.

## Reading the tests

Each [test row](tests.tsv) identifies a platform and a source variant. A dash means no result in that column. The base row is the unmodified reference. The reference result describes running the proposed Minuit2 unit tests against the reference headers and library.

- A test name identifies a failing test. `unavailable-api` means the test needs a declaration or symbol absent from the reference. This establishes that the API is new. It does not show a failing numerical assertion.
- `passes` means no failing Release test in that file. For example, the matrix lifetime and debug logging tests also need instrumentation or another build configuration. The [mutation experiments](../../audit-2026-12-31/mutations/README.md) test whether the added checks can distinguish specific wrong results.
- `component` identifies a MathCore or RooFit variant without a dedicated standalone Minuit2 run. For changes shared with these components, the ordinary Minuit2 tests can pass unchanged. Consult the corresponding component study for the relevant test.
- `compile-error` marks a superseded test that fails the Linux dangling-else check. Use `outer-machine-limit` for the corrected experiment. `no-result` records the Linux Release comparison for `fumili-debug-lifetime` which stopped without a test summary.
- `release` and `asan` are passing unit counts in the two configurations. `ctests` counts passing standalone Release CTests. These columns cover 78 variants on macOS and 77 on Linux. Each completed standalone run has 14 passing CTests.
- On Linux the reference leaked 1,424 bytes in 100 allocations. The Debug column isolates address errors with leak checking disabled on that platform. Two columns show the separate leak-enabled run. `linux_matrix_control` counts passing tests when adding only the [move-assignment repair](../../audit-2026-12-31/matrix-move-storage.patch) with leak detection enabled. The repair itself has zero leaked bytes without that control. A passing control does not mean the isolated patch fixes the leak.
- The ROOT columns come from builds with RooFit. The comparison uses the name and outcome of each test, including missing and additional tests. A passing comparison has zero outcome changes. The macOS arm64 reference passes 720 of 721 tests and the Linux x86-64 reference passes 724 of 725. Both fail `gtest-roofit-histfactory-testHistFactory`. The tables here compare the same configuration per platform. Additional Linux builds with implicit multithreading have a different reference suite.

The unit and full-build scopes differ. The standalone build contains the Minuit2 portion of a change, so the component tests and changes to downstream consumers run separately. Two HESSE experiments (`hesse-goal` and `hesse-edm-goal`) include release-note edits in the catalog which do not enter the compiled comparison. `numerical-derivative-cache` has a RooFit caller change covered in the full build. The numerical panels exercise serial Minuit2. The [parallel checks](../../audit-2026-12-31/parallel.md) cover MPI and OpenMP separately.

## Reading the fit comparison

In each [numerical row](numerics.tsv), one variant runs against its same-platform baseline. The [grid](sample_grid.py) uses 12,000 fits in each of seven precision and objective settings with strategies 0, 1 and 2, for 252,000 runs. The same seeds recur across settings. The reference has 249,614 valid MIGRAD results on macOS and 249,639 on Linux. Compare against the local reference because the generated samples differ between standard libraries.

[The probe](precise.py) compares status, observed and reported calls, and hexadecimal floating-point values, including the returned states. It runs the follow-ups for valid MIGRAD results. Counts in the table are **runs with a difference**, including the columns named for counts. They are never sums of evaluations.

- `changed` means any field differs, including an invalid result or later operation. `lost` and `added` count transitions out of and into valid MIGRAD status. `valid_migrad_changed` counts changed MIGRAD records among all originally valid MIGRAD fits.
- `MINOS`, `CONTOUR`, `HESSE` and `POST` count differences only where both MIGRAD results were valid. `HESSE` starts with the user state and `POST` updates the original minimum. The last two columns isolate validity changes after the latter operation.
- The MINOS columns distinguish actual FCN calls, validity and limit flags, reported calls, numerical limits and fitted endpoint states. Contour columns separate reported and measured calls from vertex counts and coordinates. Several fields can change on the same fit.
- `edm-machine-limit` and `outer-machine-limit` gain 660 originally invalid MIGRAD results on macOS and 694 on Linux with no change to originally valid MIGRAD records on this panel. That comparison leaves out the follow-up quality of newly valid fits. See the [separate analysis](../migrad-machine-limit/outer/README.md).
- `hesse-edm-goal` and `hesse-goal` change 232 post-HESSE validity decisions on macOS and 250 on Linux. The numbers are independent from the [smaller grid](../edm-goal/README.md). `edm-goal-info` changes none of the recorded values.
- No variant in this table loses a valid MIGRAD flag on this specific grid. [Scale-dependent cases](../scaling/README.md) and [precision-sensitive profiles](../profile-precision/README.md) expose losses the common comparison misses. Even a changed flag that becomes valid can accompany a wrong result.

## Repeating a comparison

Start with the [build instructions](README.md). Use one catalog variant at a time, retaining the same label for its patch and binaries. Run [evidence.py](evidence.py) on the log directories, and [leak-control.sh](leak-control.sh) on Linux. The pairwise counts can be regenerated from the completed validation directory with

```sh
python3 "$scripts/precise.py" seed-edm edm-goal-info > paired.log
python3 "$scripts/paired_results.py" local=paired.log > local.tsv
```

The converter rejects repeated names, inconsistent validity totals and unknown fields. The output is a measurement record. Use focused tests and independent references to assess the direction of changes.
