# Modernising Minuit2 so that memory errors cannot happen

Study of ROOT `5a24534344` (`math/minuit2`, 148 files, 21,000 lines), 2027-01-01. Nothing was changed in ROOT. Experiments ran on macOS arm64 only. "Estimate" marks what was not measured.

## Summary

**Old C++ explains only part of the errors.** Of 17 defects found by static analysis and audit, 8 are an index without a check, and most of these are in `std::vector` or `std::array`. The MINOS read past three values is in a `std::array<double, 3>`. Modern containers do not check `[]`. What helps is a checked access at the entry points, and storage that a hardened standard library can check.

**Standard: C++17.** ROOT requires it since 6.30 and tests 17, 20 and 23. No plan to raise it was found. Nothing recommended here needs C++20.

**Freedom to change:** ROOT promises source compatibility for patch releases, not fully for minor releases, and no binary compatibility. Classes that users derive from should stay as they are. Storage and builders can change.

| Order | Step, one pull request each | Size | What it prevents | Speed |
|---:|---|---|---|---|
| 1 | Check index, name and size where users enter: `.at(n)` instead of `assert` in `MnUserTransformation`, two size checks in `MnUserParameterState` | 13 asserts, +16 −27 in the prototype, about 10 more (estimate) | wrong index, unknown name, too small covariance: an exception instead of silent damage | no difference |
| 2 | Store `LAVector` and `LASymMatrix` in `std::vector<double>`, delete `StackAllocator` | **+96 −422** | leak, double free and use after move in the matrix classes. Bad matrix indices become visible to a hardened library | 0 to 4 % in time, same results |
| 3 | Mark constructors that keep a reference with Clang's `lifetimebound` | +33 −8 for five headers | Clang warns about references to temporaries while compiling. It found all three known cases | none |
| 4 | Delete the line searches behind `USE_OTHER_LS` | about −520 | nothing directly. It cannot be compiled: it includes `Math/Minimizer1D.h`, which is not in ROOT | none |
| 5 | Ask first: deprecate `minuit2_mpi`, later delete `MPIProcess` | about −490 | untested code with variable-length arrays and manual `delete` | none |

**First the small fixes.** Fourteen are prepared, together +207 −68 source lines. They cover most of the known defects, not all: an unknown name and the integer overflow are not among them. The steps above make the next ones harder to write, and should follow in this order, one at a time.

**Leave alone:** the numerical kernels (`mneigen`, `mnvert`, `Mndspmv`), the text plot beyond its small fix, `unsigned int` indices in general, the expression templates, `new Data` inside `shared_ptr`, and the FCN interfaces.

**Continuous integration:** ROOT already runs Minuit2's tests with AddressSanitizer. It found none of these defects, because no test reaches them. Tests for rare paths matter more than another tool.

**Decision needed from ROOT for step 1:** is an exception welcome for a wrong index? The coding conventions prefer error codes where they are enough. Here the functions return values or `void`, so there is no place for a code.

## 1. C++ standard

| Question | Answer | Evidence |
|---|---|---|
| Minimum of ROOT | C++17, since 6.30 | `cmake/modules/CheckCompiler.cmake:194` "We stick to C++17 as a minimum value"; release notes 6.30 |
| Allowed | 17, 20, 23, default is that of the compiler | the same file, lines 154-203 |
| Standalone Minuit2 | 17 by default | `math/minuit2/StandAlone.cmake:2` |
| Tested | 23 in eight Linux and macOS configuration files, 20 on several special builds, the rest with the compiler's default | `.github/workflows/root-ci-config/buildconfig/*.txt`, `root-ci.yml:425-476` |
| Plan for C++20 | **None found** in the clone, the GitHub search or the forum. In [July 2026](https://root-forum.cern.ch/t/is-it-time-for-root-to-c-std20/64957) the answer was "C++17 is only the minimum required standard" | `StandAlone.cmake:44` only says that the span copy can go when the minimum is raised |
| What holds it back | Probably RHEL 8, the oldest system supported by 6.44. Its default GCC 8 has no `<span>` (inference) | release notes 6.44 |
| iminuit | C++17 | its `CMakeLists.txt` |

| Available now | Only with C++20 or later |
|---|---|
| `std::array`, `unique_ptr`, `optional`, `string_view`, `[[nodiscard]]`, `if constexpr` | `std::span` of the standard library, which a hardened library checks |
| `std::span` from ROOT's own copy (`ROOT/span.hxx`) | concepts, ranges, `std::format`, `std::source_location` |
| `ROOT/RStringView.hxx` only includes `<string_view>` today | `std::mdspan` (C++23), `std::span::at` (C++26) |

**Two traps with `std::span`:**
- ROOT's copy has no check in `operator[]` (`span.hxx:300`), not even in debug builds.
- It has `.at()`, but the `std::span` of C++20 and 23 does not. Code with `span.at(i)` compiles with C++17 and fails with C++20.

## 2. What is public

All 85 headers in `inc/Minuit2` are installed. So formally everything except `src/` is public, also `StackAllocator`.

**Policy** ([ROOT versioning](https://root.cern/about/versioning/), not in the repository):
- Patch releases: user source code still compiles.
- Minor releases: "does not fully guarantee user code backward compatibility". Changes are usually preceded by a deprecation and are in the release notes.
- "ROOT does not guarantee ABI backward compatibility across versions."

**Practice in Minuit2:** internal changes come without a deprecation, and visible ones with a release note.

| Change | Release or date |
|---|---|
| [#6918](https://github.com/root-project/root/pull/6918): own reference counter replaced by `shared_ptr`, +48 −145. One reason was AddressSanitizer | 2020 |
| [#15037](https://github.com/root-project/root/pull/15037): `std::span` instead of `const std::vector &` in signatures | 2024 |
| [#15372](https://github.com/root-project/root/pull/15372), [#16524](https://github.com/root-project/root/pull/16524), [#17849](https://github.com/root-project/root/pull/17849): unused code, class and headers deleted | 2024, 2025 |
| Header `FCNGradAdapter.h` removed, `FCNAdapter` no longer a template | 6.38, release note |

**Files:** no Minuit2 class has a `ClassDef`, except `TMinuit2TraceObject` with version 0, which means no I/O. `LinkDef.h` lists about 30 classes for the interpreter. The matrix classes are not among them. I found no code that stores a Minuit2 object in a file, but did not test I/O with ROOT.

| Layer | Classes | Used outside | How free |
|---|---|---|---|
| Interfaces to derive from | `FCNBase`, `FCNGradientBase`, `FumiliFCNBase`, `MnTraceObject` | RooFit derives from `FCNBase`, iminuit too | **Keep.** Add virtual functions with a default only |
| Entry points | `Minuit2Minimizer`, `MnMigrad`, `MnHesse`, `MnMinos`, `MnContours`, `MnStrategy`, `MnUserParameterState`, `MnUserTransformation` | RooFit: `Minuit2Minimizer`, `MnStrategy`. MathCore: `Factory.cxx`. iminuit: nearly all | Keep signatures. Checks and private members are free |
| Results | `FunctionMinimum`, `MinimumState`, `MinosError`, `ContoursError`, `MnUserCovariance` | iminuit, also builds them | Keep the getters and constructors |
| Matrices | `LAVector`, `LASymMatrix` | iminuit uses `Data()`, `size()`, `Nrow()`, `(i, j)`. RooFit only includes the header | Keep these functions. **Storage is free** |
| Gradient tools | `NumericalDerivator`, calculators, `MnSeedGenerator`, EDM estimator | `NumericalDerivator` in RooFit, the others in iminuit | Keep the constructors, or change them with a note |
| Machinery | builders, error updators, line search, `mn*.cxx`, `StackAllocator`, `MPIProcess` | no use found in ROOT or iminuit | Free |

A GitHub code search for the macro that enables `StackAllocator` shows only copies of Minuit2 among the results I looked at. `MnPlot` has real users, so the text plot cannot simply be deleted.

## 3. Old patterns, and which defects they caused

Counts in `inc` and `src`, without comment lines.

| Pattern | Count | Where |
|---|---:|---|
| `malloc` / `free` | 1 / 1 | `MnMatrix.h`, used through `StackAllocatorHolder::Get()` in 20 lines |
| `memcpy`, `memset` | 25 lines in 3 files | 23 are in the matrix classes |
| Owning `new` / `delete` outside of smart pointers | about 10 / 10 lines | `Minuit2Minimizer.cxx` (trace object), `TMinuit2TraceObject.cxx`, `MPIProcess`, `StackAllocator` |
| Fixed C arrays | 4 | `mntplot.cxx:43-48`, the prefix stack in `MnPrint.cxx` (has a bound check). Also variable-length arrays in `MPIProcess.cxx`, not standard C++ |
| `assert` | 108 lines in 33 files | 25 in `MnMatrix.h`, 19 in `MnUserTransformation.cxx`. Release builds remove them, option `asserts` is off |
| `unsigned int` | 732 lines in 93 files | `x - 1` on an unsigned size in about 30 lines, most safe |
| Members that are references or raw pointers | 35 | calculators, `MnMinos`, `MnContours`, `MnFunctionCross`, `MinimumBuilder` |
| Unchecked downcast | 2 | `Minuit2Minimizer.cxx`, to `FCNAdapter` |
| `goto` | 40 in 5 files | 13 in `MnMatrix.cxx`, 20 in the plot, 7 in MINOS and HESSE |
| Fortran style with 1-based pointers | `mneigen`, `mndspr`, `Mndspmv`, `Mndaxpy` | `MnMatrix.cxx`. `mntplot.cxx` comes from f2c |
| Global state that can change | 3 global, 3 `thread_local` | `MnPrint.cxx`, `MnMatrix.cxx`, `GradientCalculator.h`. More in `MPIProcess` and MathCore's `MinimizerOptions.cxx` |
| Hand-written copy and move | 2 classes | the matrix classes |
| Code not active in ROOT's tested builds | about 1,200 lines | `StackAllocator`, `USE_OTHER_LS`, `MPIProcess` (only its serial part runs) |

The 17 defects of the static sweep, by cause:

| Cause | Defects | Number |
|---|---|---:|
| **Index or size not checked** | MINOS array of three; FUMILI FCN in MIGRAD (empty cache); derivatives of the wrong length; MINOS for a fixed parameter; `Scan` index; release of a constant; two parameters with one name; checks that are only asserts | 8 |
| **Object does not live long enough** | FUMILI debug temporaries; deleted trace object; `MnMinos(fcn, migrad())` | 3 |
| **"No result" has no representation** | eigenvalues of an empty covariance; state without parameters after a wrong FUMILI function | 2 |
| Fixed buffer with an index from `double` to `int` | text plot | 1 |
| Unchecked cast | `SetHessianFunction` | 1 |
| Hand-written storage | double free if memory runs out. The leak in [#24879](https://github.com/root-project/root/pull/24879) is the same kind | 1 |
| Integer too small | from 592 parameters | 1 |

## 4. What removes each pattern

| Pattern | C++17 replacement | Cost | Lines | Public header | Risk |
|---|---|---|---|---|---|
| `malloc` storage | `std::vector<double>` | measured, below | +96 −422 | private part only | low. `LASymMatrix` still needs its own move: a default one leaves `Nrow()` of the source unchanged |
| The same with `unique_ptr<double[]>` | not better: copies stay hand-written, and no library check | not measured | | | |
| `assert` on user input | `.at()`, `throw std::invalid_argument` | measured: none | +16 −27, plus 10 (estimate) | no | an exception where a wrong program went on. iminuit would show `IndexError` |
| Reference to a minimum | store a `FunctionMinimum` by value, it is one shared pointer | one reference count | +4 −4, prepared | private part | low |
| Other stored references | `lifetimebound` for Clang, empty macro for GCC | none | +33 −8 | yes, no effect on callers | low |
| Raw pointer to the trace object | owner `unique_ptr`, and the builder must forget the pointer. `unique_ptr` alone does not help | none | +17 −8, prepared | one function | low |
| Unchecked cast | `dynamic_cast` with a message | once per setup | +18 −2, prepared | no | low |
| `char` line buffer | `std::string` lines, and a range test before `int()`. `std::string` alone does not help, `[]` is unchecked | none for fits | small fix +39 −27, prepared; rewrite of 333 lines to about 120 (estimate) | no | rewrite: changed output |
| "No result" as an empty object | test for size 0. `std::optional` would change public signatures | none | +3, prepared | no with the test | `optional`: high |
| Integer overflow | `std::size_t` in the matrix size, a cap for call limits | none expected | about 20 (estimate) | partly | low, and almost nobody needs it |
| 1-based pointers | 0-based loops over `operator()(i, j)` | not measured, on the hot path | about 300 (estimate) | no | **high**: rounding can change |

### Measured speed

MIGRAD with strategy 2 and a cheap function, so the worst case for the matrix classes. Best time of 7 alternating runs, and instructions of the process, relative to the reference. Other jobs were running, so differences of about 4 % in time are noise. All variants gave bit-identical sums of values and errors.

| Parameters | Reference | `std::vector` time | instructions | with a check that always runs: time | instructions |
|---:|---:|---:|---:|---:|---:|
| 2 | 7.3 µs | 1.03, 1.04 | 0.99 | 1.03 | 1.00 |
| 5 | 11.8 µs | 1.00, 1.03 | 0.99, 1.00 | 1.01 | 1.01 |
| 10 | 19.7 µs | 0.99, 1.00 | 1.00 | 1.01 | 1.02 |
| 30 | 115 µs | 1.00, 0.99 | 1.02 | 1.01 | 1.05 |
| 100 | 3.3 ms | 1.01, 0.99 | 1.05 | 1.01 | 1.07 |

MINOS with 2, 5 and 10 parameters: time 1.00 to 1.04, instructions 0.99 to 1.00. Two numbers are two sessions, the second one with the final patch.

The patch passes the 30 unit tests and 14 CTests in Release, and both in Debug with AddressSanitizer. It also passes the two tests of #24879. It compiles with C++17, 20 and 23 (`MnMatrix.cxx`), and all 24 binding files of iminuit accept the new header. Not run: Linux, full ROOT, RooFit, the iminuit test suite. One behaviour changes: assigning a smaller matrix to a larger one resizes it, and no longer throws.

## 5. Notes on the steps

1. **Entry checks.** Take the reference with `.at(n)` first, before any member is changed. The prototype did it last in `Fix` and `Release` and would leave a changed state after the exception. An unknown name gave `out_of_range: no parameter with the name typo` instead of silence. Two parameters with one name are not caught, that needs its own fix. The checks in `MnUserParameterState` were not built.
2. **Matrix storage.** After #24879, whose tests protect it. Two commits: storage, then the allocator. A note in the release notes for the allocator classes.
3. **`lifetimebound`.** The warning is on by default in Clang. It reported the FUMILI temporaries and both forms of `MnMinos(fcn, migrad())`. No warning in the unit test file or in seven other source files. GCC ignores it, so it acts only in the Clang and macOS builds of ROOT, as a warning.
4. **Line searches.** `MnLineSearch.cxx:21-29` and `314-817`, seven lines in the header.
5. **MPI.** Off by default, and no configuration in ROOT's workflows turns it on. Both `README.md` and `StandAlone.cmake` call its bindings outdated. But the 6.42 and 6.44 release notes say explicitly that the option stays when another MPI option was removed. So ask. Three source files use `MPIProcess` for their loops and would need an edit.

**Errors prevented per line:** step 1 is best, then the small fixes, then 3, then 2. Steps 4 and 5 prevent no known error. They leave about 1,000 lines less to read.

### What modern C++ would not have prevented

| Defect | Why |
|---|---|
| MINOS: a value exactly on the target is sorted to the wrong side | logic (`>` and exact comparison). A check turns a silent bad read into a stop, the fit is still lost |
| `Scan`: `>` instead of `>=`, and 0 points that wrap to 4 billion | logic and unsigned arithmetic |
| Gradient of a FUMILI function ignores its argument | design of the interface |
| Two parameters with one name | rule not enforced |
| HESSE on a copy of a minimum changes the original | `shared_ptr` is modern, sharing is the problem |
| Initial covariance loses the wrong row if a parameter is fixed | logic |
| `2. * (a + b)` loses the factor when a matrix is constructed from it | logic in the expression templates. Still there with `std::vector` |
| `assert(false)` for an allowed case | wrong assumption |
| Race on global strings in MathCore | needs a design without writes in getters |

## 6. Hardening without code changes

**What ROOT does today**

| Check | In CI? |
|---|---|
| AddressSanitizer | **Yes**, one build (`alma10-asan`), asserts not switched on. Minuit2 and its tests are part of it |
| Assertions | Yes: two Debug builds and one with `dev=ON` |
| UndefinedBehaviorSanitizer, ThreadSanitizer | No |
| `_GLIBCXX_ASSERTIONS`, libc++ hardening | No, no match in `.github`, `cmake` and `CMakeLists.txt` |

**What each would report.** 27 small programs, one or more per defect, built at `-O2`:

| Build | Programs with a report |
|---|---:|
| Normal release build | 0 clear reports. 11 crash, **16 run on silently** |
| With assertions | 13 |
| AddressSanitizer and UndefinedBehaviorSanitizer | **27** |
| Hardened library (libc++ "fast" or `_GLIBCXX_ASSERTIONS`) | 11 |
| The same, with matrices in `std::vector` | 14 |

So step 2 lets the hardened library see three more cases. Two of them are silent today: MINOS and contours for a fixed parameter.

**Cost of the hardened library** for the same fits, 2 to 100 parameters:

| | Time | Instructions |
|---|---|---|
| libc++ fast | 1.00 to 1.10 | 1.01 to 1.20 |
| libc++ fast, matrices in `std::vector` | 1.01 to 1.18 | 1.00 to 1.32 |
| GCC 16 with `_GLIBCXX_ASSERTIONS`, from 5 parameters | 0.96 to 1.02 | 1.01 to 1.09 |

**Recommendation**
- **The existing tests would have caught none of the defects with any of these tools.** An earlier sweep ran them with sanitizers and the hardened library, without a finding. New tests for rare paths come first. The prepared fixes bring them.
- Then `-fsanitize=undefined` for Minuit2's tests is worth a try. It is the only one that reports NaN converted to `int` in the plot.
- `_GLIBCXX_ASSERTIONS` in one Debug build is one line in the workflow and covers all of ROOT. It may find errors in other packages, so the ROOT team has to want it. For Minuit2 alone it adds nothing to AddressSanitizer in these 27 programs.
- Use it with C++20 or later, otherwise `std::span` is ROOT's unchecked copy.
- Not recommended for released builds or wheels: a silent bad read becomes the end of the user's process.

## Reproduce

[matrix-vector.patch](matrix-vector.patch) is the experiment for step 2, not a finished pull request. [bench.cxx](bench.cxx) is the fit. Build Minuit2 standalone once per variant with `-O2 -DNDEBUG`, link `bench.cxx` to `bench-NAME`, then run `python3 compare.py base,vec` (macOS, it reads the instruction count from `/usr/bin/time -l`).
