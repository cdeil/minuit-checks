# What does ROOT #24707 fix?

**It separates storing an interior value from starting a search.** The [draft at 69784e8](https://github.com/root-project/root/pull/24707) fixes the displaced HESSE centre in [iminuit #1106](https://github.com/scikit-hep/iminuit/issues/1106). MIGRAD still starts away from a nearby limit. The PR even [tests this explicitly](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/test/testMinuit2.cxx#L624-L660).

| [Four problems](https://christophdeil.com/minuit-checks/transforms/#problems) | Effect of the PR | Next improvement |
|---|---|---|
| 1. Geometry | Unchanged. The sine still flattens at the ends. | Use the physical slope or a feasible trial before accepting a boundary minimum. |
| 2. Starting rule | Partial. Interior values survive ordinary conversions. [The minimizer](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/ModularFunctionMinimizer.cxx#L34-L59) still shifts nearby starts. Exact endpoints still move in the transform. | Evaluate the requested start first. Keep any inward trial separate and compare its cost. |
| 3. Rounding | [Improved both ways](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/MnParameterTransformation.cxx#L38-L78). Compute small distances directly. Precision of the stored angle still matters. | Compare the [outer 1% with the old guard](band.md). Check the [targeted results](ci.md) before rerunning CI. |
| 4. Error estimation | HESSE can now sample at the right centre. Its step selection is unchanged. | Check probe positions in physical coordinates, resolve mixed derivatives and flag inadequate measurements. |

**Review first.** [The outer 1% proposal](band.md) kept all draft passes on the two targeted grids and changed fewer random fit outcomes than the draft. The old guard preserves more of the parent’s results. Neither removes every regression.

**CI follow-up.** [The two RooFit failures and the Intel mismatch](ci.md) need different changes. Both smaller bands passed all 141 active tests in both RooFit files on Linux. The draft passed 139. The large-angle test needs the [same sine overload](sine-test.patch).

[Precision comparison](../../../checks/maps/). With analytic gradients on Linux, switching the transformation to double reduces the parent's passing fits from 534 to 442 out of 544. Both draft builds get 542. On the Mac the narrow variant recovers eight and loses 12 numerical-gradient cases relative to the draft across 672 inputs. Review this trade-off before changing the PR.

## Direct test of the actual PR

In [this C++ probe](probe.cpp) the cost is (x − 1.5)² with limits [0, b]. The start is optimal. A move of 1 in either direction increases the cost by 1. HESSE and MIGRAD use independent copies of the input. Numerical gradients, initial step 0.1, Apple Clang 21 on macOS arm64.

| Revision | b | HESSE first x | HESSE error | MIGRAD first x | Fit x | Fit error |
|---|---:|---:|---:|---:|---:|---:|
| Parent 13fa475 | 10⁹ | 953.674 | 0.81673 | 953.674 | 1.50091 | 0.99984 |
| PR 69784e8 | 10⁹ | 1.5 | 0.99999 | 953.674 | 1.50091 | 0.99984 |
| PR 69784e8 | 10¹² | 1.5 | 0.98851 | 953,674 | 1.49139 | 0.98984 |
| PR 69784e8 | 10¹⁴ | 1.5 | 0.54737 | 95,367,401 | 1.50130 | 0.54750 |
| PR + narrow arithmetic | 10¹⁴ | 1.5 | 0.54737 | 95,367,401 | 1.50131 | 0.54750 |

At 10¹⁴ the PR marks the fit valid with an accurate covariance. The direct HESSE probes land at **6.35 and 24.70**, both above 1.5. The estimate fails even though the true 1σ interval [0.5, 2.5] fits comfortably inside the bounds.

The probe also prints the square root of the external variance. With b = 4 it is 1.00000 while the reported error is 0.95614. [ROOT uses a local derivative for covariance and averages two finite excursions for the error](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/MnUserTransformation.cxx#L109-L153). At b = 10¹⁴ **both** estimates fail.

## How to proceed

1. **Keep the conversion fix small.** Review [percent.patch](percent.patch) and [sine-test.patch](sine-test.patch) on top of the published draft. Keep the [narrow arithmetic](../../../checks/minuit2-limits/narrow.diff) as an alternative if compatibility takes priority. The [first CI run](https://github.com/root-project/root/pull/24707#issuecomment-7842209423) exposed sensitivity to ordinary rounding. [Compatibility study](../../../minuit2-limits.md).
2. **Make a separate HESSE change.** The [step experiments](../../../checks/minuit2-limits/hesse/) bring 0.54737 to 0.99999 on the simple parabola. With correlated coordinates they give 1.02061, or 0.99994 with symmetric mixed differences. Smaller steps can amplify noise. [Measuring the physical distances](../hesse/) fixes both examples, but introduces regressions during minimization. Keep that experiment separate.
3. **Test a different start policy separately.** The PR reports more false convergence when its displacement is simply removed. Try the start and a local feasible step based on the user’s error estimate. Compare both with a possible exact boundary solution. Test both ends, relabelled units, coupled parameters, finite precision and budgets. Check for downhill feasible directions again at convergence. [A local angle and physical checks](../coordinates/) worked well on wide intervals, with two prior passes lost.
4. **Report search and uncertainty quality separately.** A constrained optimum can be valid without supporting symmetric errors. Expose a reason when curvature is unresolved and offer a profile on the feasible side. A different constrained solver could be optional. Picking a stable sine formula should be automatic.

## Run

From minuit-checks, with a ROOT clone containing the public PR commit

```sh
git -C "$HOME/code/oss/root" fetch origin refs/pull/24707/head
patches/root/two-sided/run.sh "$HOME/code/oss/root"
```

[The script](run.sh) uses a temporary archive, with no checkout changes. The third build reconstructs the PR using the published narrow arithmetic in place of its transformation file. Optional patch paths after the repository are applied cumulatively to that build. Each build also runs the [five HESSE stress cases](../../../checks/minuit2-limits/hesse/stress.cpp) and [flux unit comparisons](../../../checks/scaling/root.cpp). The website’s earlier [HESSE-only experiment](https://christophdeil.com/minuit-checks/limits/#hesse) uses just the conversion patch. Its live solvers use released builds.
