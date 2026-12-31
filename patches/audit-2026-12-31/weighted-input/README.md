# Weighted one-dimensional input with assertions enabled

[Patch and unit test](weighted-one-dim.patch) · [Ten input checks](constructors.cxx) · [Gaussian fits](locations.cxx) · [Replay](run.sh)

A client of ROOT `5a24534344` built with assertions enabled aborts on the first line of this ordinary input setup.

```cpp
ROOT::Fit::UnBinData data(2, 1, true);
data.Add(0.25, 2.);
data.Add(0.75, 3.);
```

The expression `!fWeighted || dim >= 2` treats the weight as if it were already included in `dim`. These four inline constructors take the number of coordinates and pass `dim + 1` to `FitData` for weighted input. A single coordinate and one weight occupy two columns. The [change](weighted-one-dim.patch) removes four redundant assertions. It keeps `dim >= 1` and leaves storage unchanged.

The four cases are the ordinary preallocated container, the range overload, the options-and-range overload and the external column iterator **without a range**. Two other interfaces currently use the total column count. Both `Append(n, 2, true)` and the ranged iterator with `dim = 2` handle one coordinate and a weight. Changing those to add one more column would break this usage. The replay exercises both separately.

## What was measured

The header determines whether the assertion is active. It is enough to enable assertions when compiling the client of a release library. Both macOS arm64 and Linux x86-64 gave these results.

| Test | Original | With the change |
|---|---|---|
| Four one-coordinate constructors with assertions | Four assertion failures | Four passes |
| Other inputs, including repeated append, a range filter and a two-coordinate iterator | Six passes | Six passes |
| New `UnBinData.WeightedOneDimensional` test with assertions | Assertion failure | Pass |
| Same test with `NDEBUG` | Pass | Pass |
| Same test with assertions and AddressSanitizer | Original assertion checked separately | Pass |

The new test lives in MathCore's `testFitter.cxx`. It checks the public dimension, size, coordinates and weights. The instrumented check covers the test translation unit with release ROOT libraries, with leak detection disabled. The integrated ROOT and RooFit runs have the same test outcomes by name as each platform's reference. The Mac build passed 720 of 721 tests and the Linux build with implicit multithreading passed 737 of 738. Both references fail `gtest-roofit-histfactory-testHistFactory`.

[Weighted fits](locations.cxx) use a normalized Gaussian with unknown mean and known width one. The expected location is `sum(w x) / sum(w)` and the corrected standard error is `sqrt(sum(w²)) / sum(w)`. There are 240 synthetic samples with four to twenty observations. Each uses five input paths including an independent array constructor. All **1,200 fits per platform** were valid. Maximum location error was below `4.49e-9` and maximum relative error in the reported uncertainty below `1.69e-9`.

Each platform produced identical records across original release, patched release and patched assertion-enabled clients. This includes 15,600 reported minimizer calls and 328,555 density evaluations on each replay. A single minimizer call can evaluate the density at many observations. These counts do not measure elapsed time.

## Reproduce

Use the [ROOT build](../../root/validation-1231/README.md) at the pinned revision and set `ROOTSYS` to its build directory with `bin/root-config`, `lib` and `include`. Set `ROOT_REPO` if the Git clone is elsewhere. Run from the checks repository root.

```sh
bash patches/audit-2026-12-31/weighted-input/run.sh
```

The script extracts the two files from the pinned tree outside the checkout, checks the installed header against the original and applies the patch to an isolated copy. It compares all result fields and both types of call counts. For the GoogleTest result, build `testFitter` with assertions enabled and run `--gtest_filter=UnBinData.WeightedOneDimensional`. To reproduce the original failure, apply just the test hunk and rebuild. The two input programs use C++17 or the standard supplied by `root-config`.
