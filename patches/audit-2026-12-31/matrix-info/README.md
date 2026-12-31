# Observing retained positive-definiteness corrections

[The patch](posdef-correction.patch) adds `MinimumError::GetPosDefCorrection()` on top of ROOT `5a24534344`. A caller with a `FunctionMinimum` can read it from `minimum.Error()`, `minimum.Seed().Error()` or any retained `minimum.States()` entry. The information belongs to the matrix represented by that error. It follows an unchanged copy and is cleared by construction of a fresh matrix estimate.

## Reading the record

- `fSpace` identifies the internal Hessian or inverse Hessian. HESSE corrects the internal Hessian and then inverts it. The variable metric builders pass the inverse Hessian directly to `MnPosDef`. These quantities precede the external parameter transform and the covariance scaling by `2 * Up()`.
- `fDiagonalShift` is the uniform addition in the original matrix's units. `fDiagonalReplacements` lists each exception set to 1 after the addition, with its internal index and original diagonal value. It also covers the single-element replacement. Off-diagonal entries are unchanged by `MnPosDef`.
- After those operations, Minuit2 scales the matrix to unit diagonal. `fMinScaledEigenvalue` is the minimum eigenvalue computed with that scaling and is absent on the Cholesky shortcut. `fRelativeDiagonalShift` is the further addition to the diagonal with that same scaling. It multiplies each already shifted or replaced diagonal entry by `1 + fRelativeDiagonalShift` in the input units. The sum of the computed minimum and this addition gives the nominal final minimum eigenvalue in the **same scaling used for the eigenvalue check**. The algorithm performs no subsequent measurement or positivity certification.
- These are the operations applied to the immediate input. Rounding, replacement and inversion can prevent exact recovery of that input from the returned covariance. The record can contain nonfinite values if the existing arithmetic produces them.

An empty result tells the caller that the error has no record of a retained direct `MnPosDef` correction. It can cover discarded HESSE calculations, successful Davidon or BFGS updates, and fallback matrices from failed inversion. A later HESSE result replaces the current covariance without removing records from states already present in `FunctionMinimum::States()`. The existing logs may describe temporary or unrecorded corrections. This covers `MnPosDef`, including its scalar replacement. Other regularizations and seed heuristics have their own code paths. The `MnHesse` overload returning only `MnUserParameterState` and interfaces returning only the external covariance do not expose this native record.

## Cases checked

[The focused probe](probe.cxx) runs against both sets of headers and libraries. It turns on Minuit2 warnings and prints the new fields only when built against the patch.

| Case | Observation |
| --- | --- |
| Analytical and numerical HESSE at the origin of `x² + y² + 4xy` | Internal Hessian with diagonal 2 and off-diagonal 4. The scaled minimum is −1 and the scaled diagonal addition is 1.003. The matrix inverted by HESSE has diagonal 4.006 and off-diagonal 4. The magnitude shown in the record applies before inversion. |
| Numerical HESSE on the same fit with strategy 3 | Logs a candidate correction. The uncorrected inverse is retained and carries no record. Strategy 3 leaves the analytical path's existing forced repair in place. |
| HESSE on `−x² + y²` | A raw shift near 2.5 precedes the Cholesky shortcut. On master, `HasAccurateCovar()` is true on this branch even though the matrix was shifted. With numerical forcing disabled, the original inversion fails and the fallback has no record. |
| Analytical HESSE with `x` limited to `[-2, 2]` at the origin | The internal `xx` derivative is −8 because the transformation's first derivative is 2. The raw shift is near 8.5. |
| Analytical HESSE with Hessians `diag(-2, 2)` and `diag(-3, 1)` | Identical matrices, statuses and `Dcovar()` in the two returned `MinimumError` objects. They record different raw shifts, near 2.5 and 3.5. During HESSE the original curvature is also present in `Grad().G2()`. The new record exposes the applied operation without replaying the branch. |
| Variable metric builder on a quadratic with a supplied indefinite inverse-Hessian seed | An uphill Newton direction triggers a scaled shift of 1.003. With a large constant offset, the line search cannot see an improvement and returns the repaired inverse Hessian. A repeat with visible improvement invokes the Davidon or BFGS updater. Each returns a new inverse Hessian and clears the record, although the old correction influenced the search. |
| Direct `MnPosDef` on `diag(-2e16, 2)` | Master cancels the raw addition at the first entry and returns nonfinite results. The separate `shift-status` branch replaces that entry by 1. Its record includes the original value −2e16, index 0 and the raw addition 2e16. |

The tests also check that a second pass which leaves a corrected matrix alone retains its record. Recomputing a positive-definite Hessian replaces the current record and keeps the older one available on its earlier error.

## Validation

- Standalone macOS arm64, Apple Clang 21. Release passed 32 of 32 gtests and 14 of 14 CTests. Debug with assertions and AddressSanitizer passed 32 of 32 gtests. The new tests do not compile against baseline headers, which lack the accessor. Both builds run the same focused C++ probe and print identical existing error fields. Independently dropping the HESSE propagation or the no-op recheck propagation caused its corresponding test to fail.
- [The fit grid](fit-grid.cxx) ran 6,000 two-well MIGRAD fits and 6,000 explicit HESSE follow-ups. It varied units, offsets, limits, derivative availability, strategy and initial covariance. Existing fields agreed in every emitted result, including available matrices, parameters, calls, status and EDM from retained stages. There were 5,627 valid results after MIGRAD and 5,591 after HESSE in each build.
- The separate status and rounding changes in `shift-status` (`6c46ca81db`) are compatible. When rebasing the patch onto it, preserve its three-argument constructor, preserve `err(i, i) <= 0.` as the replacement condition and set `acceptedStatus` to `MnMadePosDef` when `dg > 0.`. This combination passed 33 of 33 Release gtests. Its focused probe and fit grid matched the unmodified `shift-status` numerical output.
- High-level ROOT, RooFit, dictionary generation and Linux have not been tested here. The private payload allocated by the inline `MinimumError` constructors grows by a pointer. Native consumers should rebuild with matching headers and library.

[Run the probes](run.sh) with the two sets of standalone builds. Each source path must contain `math/minuit2`, `math/mathcore` and `core/foundation`. Each build path must contain the static libraries in `lib/`. The script saves the old result fields for comparison and prints the patched diagnostic records.

```sh
./run.sh BASELINE_SOURCE BASELINE_BUILD PATCHED_SOURCE PATCHED_BUILD
```
