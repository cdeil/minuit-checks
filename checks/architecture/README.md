# Inside Minuit2 and iminuit

[Explore the architecture](https://christophdeil.com/minuit-checks/architecture/) or reproduce the measurements from the repository root. The [runtime probe](probe.md) covers callback counts, argument ownership, output and contour accuracy.

## How much code belongs to each layer?

```sh
python3 -m checks.architecture.measure
```

[measure.py](measure.py) checks [size.json](../../docs/architecture/size.json). Add `--write` to regenerate it. The script reuses the [source inventory](../inventory.py) and its Git revisions. Use Python 3.13 or later and Git with `clone --revision` if the pinned commits are missing locally.

- [ROOT 13fa475](https://github.com/root-project/root/tree/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2) covers the Minuit2 headers, implementations and test programs under `math/minuit2`. C++ tests include tutorial drivers and fixtures.
- [iminuit 382dc9c](https://github.com/scikit-hep/iminuit/tree/382dc9c54cd93ac9aa3e250bfe1020241637b0a4/src) covers its own Python, type stubs, C++ bindings and Python tests. The external solver, pybind11 library and build products are excluded.

Each file maps to one primary responsibility. The two numbers per file are physical lines and a code-line estimate. For C++ the script removes block and line comments while retaining quoted literals, then skips empty lines. This includes preprocessor directives, braces and inactive conditional code. For Python it skips docstring ranges identified by the syntax tree, blank lines and lines beginning with a comment. These are size estimates. Neither metric measures CPU time or test coverage.

| ROOT Minuit2 scope | Files | Physical | Code |
|---|---:|---:|---:|
| Search, derivatives, uncertainty, linear algebra and precision | 54 | 8,738 | 5,548 |
| SIMPLEX, SCAN, combined and FUMILI | 32 | 3,649 | 1,674 |
| Parameters, state, entry points and objective interfaces | 43 | 4,840 | 2,616 |
| ROOT integration, MPI, printing, trace and plots | 17 | 3,674 | 2,449 |

The first two rows account for 59% by either metric. The first alone accounts for 42% of physical lines. The boundary depends on the question. For example, parameter conversions do numerical work and also maintain user state. The estimate puts them in the third row. FUMILI includes its own entry point in the second row. Moving individual classes changes the percentages.

The dispatch table lists direct subclasses of six selected abstract interfaces. The scanner matches single-line `class Derived : public Base {` declarations in the pinned Minuit2 headers. This deliberately excludes indirect subclasses, external clients and inheritance outside the six families. The count of implementations gives a reason to check clients before removing an interface.

## Which objects come into the Python extension?

```sh
checks/architecture/link.sh --check
```

[link.sh](link.sh) downloads and verifies two source archives. [iminuit 382dc9c](https://github.com/scikit-hep/iminuit/tree/382dc9c54cd93ac9aa3e250bfe1020241637b0a4/extern) pins [GooFit Minuit2 035820a](https://github.com/GooFit/Minuit2/tree/035820a70b41c3e29dafa1ea564b884b56ef0599) as the solver. Its code differs from the ROOT snapshot used for line counts. Both use the same MIGRAD entry and builder paths. Compare [their standalone sources](https://github.com/GooFit/Minuit2/blob/035820a70b41c3e29dafa1ea564b884b56ef0599/src/ScanBuilder.cxx) to the [newer ROOT scan](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/ScanBuilder.cxx) for one difference.

The script uses the Apple linker map and Mach-O `size -m`. The [recorded build](../../docs/architecture/link.json) used macOS arm64, Apple Clang 21.0.0, CMake 4.5.2, Ninja 1.13.2, CPython 3.13.14 and pybind11 3.0.4. It requires Bash, curl, tar, shasum and uv. All downloads and builds go into a temporary directory under `$MINUIT_CHECKS_DATA/tasks` (default `~/data/minuit-checks/tasks`) and are removed on exit. Use `--write` to replace the reference after reviewing differences.

1. Build the unchanged extension with CMake Release settings. List the standalone `libMinuit2.a` members with `ar -t`.
2. Run [a quadratic MIGRAD fit](migrad.cpp) using the same archives. Require a valid minimum with |F| < 10⁻⁸.
3. In the temporary source copy, omit `scan.cpp` and both `bind_scan` lines in `main.cpp`. Rebuild the extension. This isolates a single private binding. An existing [test](https://github.com/scikit-hep/iminuit/blob/382dc9c54cd93ac9aa3e250bfe1020241637b0a4/tests/test_core.py#L460-L469) depends on it.
4. Compare the three link maps. Count unique objects from `libMinuit2.a` only. The driver, binding objects, system libraries and separate `libMinuit2Math.a` archive fall outside that count. Compare the entire extension’s executable `__text` section between the two extension builds.

The C++ client selects 33 of 55 members. The extension adds `MnContours`, `MnFunctionCross`, `MnMinos`, `MnParameterScan`, `ScanBuilder`, `SimplexBuilder`, `SimplexParameters` and `SimplexSeedGenerator`. Its own print function replaces `MnPrintImpl`, bringing the total to 40. Omitting the scan binding drops `MnParameterScan` and `ScanBuilder`. The extension loses 6,212 executable bytes (1.0%). This comparison establishes the marginal code size for one binding on this toolchain. Compiler versions, optimizer options and architecture affect the quantities. Linker inclusion alone says little about which functions execute, and unused methods can disappear during optimization.

## Which checks should survive a refactor?

- Preserve the public `FCNBase` callback order and optional analytical derivatives. Compare a bounded nonstationary point with the [curvature check](../parity/).
- Verify fixed-parameter indexing in both directions. Check post-fit covariance, clipped intervals and partial contours against [known profile levels](../profiles/).
- Keep [callback and diagnostic behavior](probe.md) visible across retries, HESSE, MINOS, profiling and reset. Compare relative changes in counts within one run before imposing exact totals across platforms.
- Round-trip existing serialized states and resume the fit. Compare the next evaluations to the uninterrupted run. Preserve old C++ call sites, exported symbols, object layout and virtual ordering when targeting a binary-compatible release.
