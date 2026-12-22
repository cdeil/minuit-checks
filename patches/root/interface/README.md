# Additions to the Minuit2 interface

Three additions that the [review](../../../minuit2-review/report.md) proposes. They are developed and tested, and **not submitted**: the bug fixes go first, and these wait for feedback in [iminuit #1351](https://github.com/scikit-hep/iminuit/issues/1351).

Each patch targets ROOT `master` at [`ba4b294`](https://github.com/root-project/root/tree/ba4b2948136/math/minuit2) independently and only adds to the interface. [The test script](../test.sh) of this directory pins an older revision, so apply these to `master` instead.

| Patch | What it adds | Lines, with test | What iminuit could remove |
|---|---|---:|---|
| [restore-user-state](restore-user-state.patch) | A constructor of `MnUserParameterState` that takes everything its getters return, with size checks. `MnUserTransformation` from a list of `MinuitParameter`, and `MnUserParameters` from a `MnUserTransformation` | 160 | The last copy of a private memory layout, in `src/userparameterstate.cpp` |
| [minimum-from-user-state](minimum-from-user-state.patch) | `FunctionMinimum(state, fval, edm, up, status)`: a minimum from values, errors and an optional covariance in external coordinates | 119 | The hand-built seeds for `scan`, `hesse` without a fit and SciPy results in `src/functionminimum_extra.cpp` |
| [value-equality](value-equality.patch) | `operator==` and `operator!=` for 15 classes that hold parameters, states and results | 209 | `src/equal.hpp` and the comparisons next to it |

## What the tests show

- **Restore.** A fitted state with a limited, a fixed and a constant parameter is rebuilt from its getters. Every getter returns the same, and MIGRAD from the restored state needs the same number of calls and ends at the same value. Wrong sizes and a wrong covariance status throw `std::invalid_argument`.
- **Minimum from a user state.** Built from values and errors only, then HESSE: the errors and the MINOS interval agree with MIGRAD plus HESSE within 0.1 %. Built with the covariance: the covariance comes back within 10⁻¹² and MINOS runs directly. Checked for error definitions 1 and 0.5.
- **Equality.** Two identical fits are equal on every level. HESSE on one of them, a changed value or a fixed parameter makes them unequal. The two caches (the Hessian in `MinimumError`, the user state in `FunctionMinimum`) do not count. As for `double`, NaN is not equal to itself.

Standalone Minuit2: 14 CTests and 18 unit tests pass for each patch with Apple Clang, with GCC 16 in a debug build and with the address and undefined behaviour sanitizers. Merged with each other and with the nine open pull requests, 31 unit tests pass. RooFit was not run with these.

## Open points

- **Restore.** The constructor has ten arguments, in the order of the getters. A plain struct would be an alternative.
- **Minimum from a user state.** Without a covariance, the errors of parameters with limits come back approximately, because Minuit2 converts errors with a formula that has no exact inverse. A covariance counts as approximate (status 1).
- **Equality.** Whether NaN should be equal to itself. Today a minimum with a NaN EDM is not equal to its copy.
