# Building the standalone checks

[Validation by source variant](results.md) · [Test counts](tests.tsv) · [Paired fit differences](numerics.tsv)

The reference is [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6/math/minuit2). Use Bash, Git, CMake, Ninja, a C++17 compiler, rsync, tar, curl and shasum. Run from the minuit-checks root. The optional `GTEST_ARCHIVE` points to a local copy of the GoogleTest 1.17.0 release tarball. Either way the archive is checked against the digest in ROOT.

```sh
scripts=$PWD/patches/root/validation-1231
scratch=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/minuit2-validation
bash "$scripts/prepare.sh" "$HOME/code/oss/root" "$scratch"
cd "$scratch"
bash "$scripts/check.sh" base
```

The first command to build a variant must be `check.sh base`. The output under `bin/base` is used by subsequent comparisons. The baseline uses 30 gtests from `testMinuit2.cxx` in Release, the same tests with assertions and AddressSanitizer, and 14 standalone CTests in Release. The full ROOT build is separate. Build GoogleTest twice, using the same sanitizer settings as each test executable. On macOS, linking the Debug test to a Release GoogleTest library led to an AddressSanitizer report during test registration, before any Minuit2 code ran. The [skill example runner](../../../skills/check_examples.py) can use this directory with `--standalone "$scratch"`.

On Linux, the baseline has a leak in move assignment of the matrix types. To separate invalid accesses from the known leak, run `ASAN_OPTIONS=detect_leaks=0 bash "$scripts/check.sh" base` and also run `env -u ASAN_OPTIONS bin/base/Debug --gtest_brief=1`. Record the leak result separately on each variant, including the repair. Keep leak detection enabled when testing the repair.

Copy a patch against that revision to `patches/topic.patch` in the scratch directory and run `bash "$scripts/check.sh" topic`. Use a short name containing lower-case letters, digits or hyphens. The scratch copy is restored from the reference, so each patch should include its dependencies. The script runs the new test file against the original headers and library first. Review `logs/topic/link-before` and `logs/topic/before` for the expected missing API or failing assertion. A compilation failure for any other reason is inconclusive. The Release and Debug builds use the new source and tests. The default parallelism is four and can be changed with `JOBS`.

When comparing a change that deliberately moves the initial fit, use `profile_levels.py --all --allow-parent-change`. The default rejects a changed initial result. The opt-in mode counts those cases and checks the new, lost and revised endpoints at the corresponding centers. For changed complete contours it counts both individual level failures and the number of contours with eight distinct vertices all within 3% of the requested rise. A contour can fail more than once. These checks cover sampled vertices and leave interpolation between vertices untested.

## Exact source for each experiment

[The catalog](catalog.tsv) names the cumulative patch for each build. It includes superseded and unsuccessful experiments. A row identifies the input by its SHA-256 digest and by the Git tree obtained by applying it to the complete reference revision. A row is evidence of source identity only. Several experiments deliberately change which fits count as valid.

```sh
# In the prepared scratch directory
python3 "$scripts/catalog.py" "$HOME/code/oss/root" --copy-to "$PWD"
for name in seed-edm edm-goal-info hesse-goal; do
    bash "$scripts/check.sh" "$name"
done
bash "$scripts/../edm-goal/compare.sh"
```

Omit `--copy-to` for verification only, or pass specific variant names after the repository argument for a subset. [catalog.py](catalog.py) reads the supplied Git repository using a temporary index and object directory. It verifies the recorded tree without a local topic branch. It refuses to overwrite a different patch. Use Python 3.11 or newer. Patches in [variants](../../audit-2026-12-31/variants/) include their predecessors and are applied one at a time. Some neighboring tests require the integrated build. In particular, a standalone pass cannot exercise a RooFit job.

## Capturing the test evidence

[The extractor](evidence.py) reads the unit tests, original-library test, standalone CTest totals, leak summary and integrated test names. It does not interpret a compilation error as proof of a defect. Check that the missing API is the expected one. Run these commands from the scratch directory after the relevant builds.

```sh
python3 "$scripts/evidence.py" base seed-edm
(cd "$scripts" && python3 -m unittest -q test_catalog test_evidence test_validation test_profile_levels)
```

On Linux, capture the unmodified sanitizer result separately in `logs/NAME/leaks`. The [control run](leak-control.sh) applies just the [matrix assignment repair](../../audit-2026-12-31/matrix-move-storage.patch) to each variant and repeats the Debug tests with leak detection enabled. It cannot replace testing the original branch.

```sh
bash "$scripts/leak-control.sh" base seed-edm
```

The baseline and the seed example each had 1,424 bytes in 100 leaked allocations on Linux. The repair passes the original Debug tests with leak detection enabled. Across 77 control runs, including the baseline, the same repair removed the inherited report without a new test failure. A passing control says nothing about the statistical quality of a fit.

## Measuring changes to a fit

Use Python 3.11 or later. These commands assume that the baseline and a build named `topic` are already present in the scratch directory. All generated tables stay there. Reuse the reference tables for multiple variants from the same seed, compiler and source revision.

```sh
python3 "$scripts/measure.py" base topic
python3 "$scripts/deltas.py" base topic
python3 "$scripts/measure.py" --follow base topic
python3 "$scripts/after.py" topic
python3 "$scripts/precise.py" topic
```

[The generator](../migrad-machine-limit/probes/machine_limit.cxx) has quadratic, quartic and curved valleys. It uses two to four free parameters, a known solution, and a deterministic seed. [The grid](sample_grid.py) has three strategies and six precision and offset settings. They cover float arithmetic, deterministic perturbations, understated float noise, and three ranges of large additive constants in double precision. Each setting reuses the same 12,000 draws. Thus the 216,000 runs are repeated conditions on 12,000 objectives. The follow-up sample includes three zero-offset controls, giving 252,000 runs. Random distributions in the C++ standard library can differ across platforms. Pair only files from the same build environment.

- [deltas.py](deltas.py) compares valid flags, reported and observed counts, FCN, EDM, covariance status, call-limit flag, external coordinates, errors and covariance elements. The floating-point values in the `.states` files use hexadecimal notation. Any differing byte counts, including the sign of zero. The TSV `calls` column is the call-limit **flag**. Use `nfcn` or the explicit counters for evaluations.
- [after.py](after.py) compares rounded table entries. It checks endpoints for parameter 0 against the corresponding offset-free double-precision fit. It also checks the level of each complete two-parameter contour using the offset-free function. These are screening statistics. The zero-offset fit is itself a local minimization. A missing reference is counted separately.
- [precise.py](precise.py) independently recompiles the [instrumented generator](../../audit-2026-12-31/independent/precise-followups.py). It compares MIGRAD and, for fits valid on both sides, MINOS, an eight-point contour, HESSE on a user state and HESSE on the original minimum. Status, actual evaluations, reported counts, both MINOS errors and inner states are kept separate. The script discards the large hexadecimal logs after comparison. An empty change dictionary means every recorded row matched.

All three comparisons reject a missing or shortened sample. For a smoke test set `--fits 4` on all five commands. The first four also accept `--quick` to omit the three large-offset conditions. To test the reporting code separately, run `(cd "$scripts" && python3 -m unittest -q test_validation)`.

### Independent checks of profile levels

With NumPy and SciPy installed, use the same standalone libraries for a stricter comparison when a change leaves the parent fit intact.

```sh
python3 "$scripts/profile_levels.py" --all topic
(cd "$scripts" && python3 -m unittest -q test_validation test_profile_levels)
```

[profile_levels.py](profile_levels.py) runs the full 252,000-row follow-up grid with hexadecimal coefficients and results. It checks which previously valid sides or complete contours disappeared or moved. For lost sides and moved valid sides it measures the old level and, if available, the new one. It does the same for lost and changed complete contours. For a newly valid side it checks the direction, the exact level discrepancy and whether a ±3% bracket about the reported displacement straddles the target. For every newly complete contour it checks all eight distinct vertices against the analytic objective with the two plotted coordinates fixed. The target in this generator is one above the known minimum. A changed parent among paired valid results stops the comparison. A row without two valid parents is counted separately and cannot establish a profile improvement.

The score uses the offset-free double-precision objective with the same stored coefficients and literal conversions as the generator. An independent BFGS solve gives a proposed nuisance vector. A lower bound limits its possible excess loss. For a step `v` in nuisance coordinates and gradient `g`, bound the change from below by `g·v + Σ dᵢ vᵢ²`. A bilinear link of strength `b ≥ 0` costs at most `b/2` in the two diagonal coefficients. A convex quartic can be bounded by its tangent. For a curved link `h e²` with `e = xᵢ₊₁ − xᵢ²`, the change in the residual is `vᵢ₊₁ − 2 xᵢ vᵢ − vᵢ²`. Drop the nonnegative square of that change and retain the linear term as well as `−2 h e vᵢ²`. The program requires positive `dᵢ` and `Σ gᵢ²/(4 dᵢ) < 1e-10`. This is a check on the mathematical objective evaluated in floating point. It gives no bound on arbitrary user functions or on rounding in the original noisy objective.

Use `--fits 4` for a short test. Without `--all`, the program first selects differing rounded rows from the `measure.py --follow` files. That faster mode can miss changes below their printed precision.

### HESSE budget grid

A smaller [Rosenbrock chain](hesse-grid.cxx) isolates explicit HESSE. It compares default, very large and very small call budgets on 180 fits per budget. The instrumented increment counts only the HESSE calls.

```sh
for build in base topic; do
    bash "$scripts/probe.sh" "$build" "$scripts/hesse-grid.cxx" "grid-$build"
    "./grid-$build" > "grid-$build.tsv"
done
python3 "$scripts/hesse-grid.py" topic
```

## Building ROOT with RooFit

Place all patches in the scratch `patches/` directory before setup. A corresponding file in `full-patches/` takes precedence for the integrated build, for example when a patch includes changes to tests outside Minuit2. Supply cumulative diffs from the pinned revision, with edits to regular files. New files can be added under existing directories. The runner records their contents and refuses to discard edits when restoring the previous build. Keep this scratch directory separate from the ROOT checkout.

```sh
JOBS=6 bash "$scripts/prepare-full.sh" "$HOME/code/oss/root"
python3 "$scripts/full.py" --jobs 6 topic
python3 "$scripts/full.py" --report topic
```

The first command expands a fresh full archive, saves the union of affected files, configures a minimal RelWithDebInfo build with RooFit and testing enabled, builds ROOT and records baseline CTest XML. Subsequent runs reset the affected files from that archive and apply one patch at a time. The comparison keys on test **names** and reports new, missing, skipped and failed tests. An existing failure on both builds is printed. A changed outcome makes the command exit nonzero. Read the corresponding `.ctest`, `.xml` and `.build` logs before attributing a difference. A fresh setup is required to add patches that touch additional files.
