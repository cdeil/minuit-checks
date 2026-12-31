# A residual check at a stopped profile fit

Hold this experiment. A second estimate of the nuisance gradient recovers the single-precision Gaussian intervals with four extra evaluations per checked coordinate. It recovers few Poisson intervals and no Poisson contours. It also accepts wrong endpoints in the exact-profile grids and can change previously complete contours.

## Trial

[The patch](stencil.patch) checks the fitted nuisance point after conditional MIGRAD fails its EDM test. It uses the original FCN and the failed fit's internal inverse Hessian. It does not launch another minimization, change finite-difference steps in MIGRAD, or clear the fit's invalid status. The profile consumes the result if the residual check passes. Outer MIGRAD and the default-precision path execute the original algorithm.

For coordinate `i` use the internal distance scale `sqrt(2 Up V_ii)`, where `V` is the estimated inverse Hessian. Evaluate the FCN at distances of 0.25 and 0.125 in each direction without changing the fixed parameters. Normalize FCN differences by `Up`. Check that the mapped external coordinates make a monotone stencil and that the two curvature estimates are positive and approximately agree after allowing for FCN roundoff. Extrapolate the derivative using the two central differences, `(4 g_inner - g_outer)/3`. Add an allowance for their disagreement and for the declared roundoff estimate, `epsilon (abs(F) + Up) / Up`.

In these scaled coordinates the estimated `EDM / Up` is one quarter of the quadratic form of the gradient with the normalized inverse Hessian. Taking the square of the sum of absolute derivative bounds in place of the quadratic form is conservative for that matrix. The trial compares this residual to the usual factor-of-ten EDM threshold. The estimated inverse Hessian and stencil error allowances are local models. They give no bound on a distant nuisance minimum.

## Single-precision likelihoods

ROOT `5a24534344`, Release, Apple Clang 21.0.0, macOS arm64. The benchmark uses single-precision FCNs and a declared precision of `1e-7`. A valid interval needs both ends valid, and a complete contour needs eight distinct vertices. The evaluation counts are from the actual FCN callbacks. [Likelihood definitions and scoring](../likelihoods.py)

| Seeds | Model | Valid MINOS intervals, baseline → trial | Complete contours, baseline → trial | Fit and MINOS evaluations | Contour evaluations |
| --- | --- | ---: | ---: | ---: | ---: |
| 0–99 | Gaussian | 100 → 200 / 200 | 3 → 100 | 11,264 → 12,540 | 4,707 → 13,339 |
| 0–99 | Exponential decay | 300 → 300 / 300 | 100 → 100 | 19,465 → 19,465 | 28,917 → 28,917 |
| 0–99 | Poisson | 98 → 104 / 396 | 0 → 0 | 42,053 → 50,439 | 5,772 → 9,076 |
| 100–199 | Gaussian | 100 → 200 / 200 | 3 → 100 | 11,440 → 12,730 | 4,411 → 13,572 |
| 100–199 | Exponential decay | 300 → 300 / 300 | 100 → 100 | 19,374 → 19,374 | 28,951 → 28,951 |
| 100–199 | Poisson | 97 → 99 / 400 | 0 → 0 | 42,379 → 50,700 | 5,897 → 9,059 |

The paired replay of all 600 runs preserved each parent fit, all 2,163 previously valid sides, and all 206 complete contours including every vertex. The trial added 477 sides and 194 complete contours. With default precision the 600 records matched exactly, including evaluation counts. The largest completed Gaussian contour discrepancy was 0.188% of the requested level. The largest absolute endpoint discrepancies were 0.123% of the double MINOS error for Gaussian, 0.008% for decay and 0.624% for Poisson.

An instrumented replay of the first 100 Poisson datasets reached the final residual comparison on 772 failed conditional fits and passed 193. Another 53 stopped at the curvature check and 14 lacked a positive-definite covariance. Removing only the roundoff term from the recorded residual would let 127 more comparisons pass. On 437 of the 772 comparisons, the extrapolated derivative magnitude alone already exceeded the threshold. In a separate build that discarded the roundoff and derivative-disagreement terms from the final comparison, the actual Poisson replay still recovered only 128 of 396 intervals and zero contours. The uncertainty allowance explains part of the rejection rate. The nuisance coordinates at many failed fits have a large estimated residual even without that allowance.

## Analytic profiles and evaluation budgets

Default-precision output matched byte-for-byte on the 179,112 configurations below. “Double right” counts newly valid single-precision ends more than 3% off the exact endpoint where an unmodified double-precision fit returns a valid endpoint within 3%.

| Grid | Baseline valid sides | Trial valid sides | Trial gains >3% off exact | Of those, double right |
| --- | ---: | ---: | ---: | ---: |
| Correlated | 7,222 | 7,235 | 0 | 0 |
| Shoulder | 100,718 | 119,155 | 1,615 | 1,561 |
| Bounded wells | 44,779 | 60,936 | 8,423 | 86 |
| Oblique wells, seed 949 | 22,456 | 32,612 | 6,557 | 57 |

The correlated count compares to the analytic profile at the fitted minimum. The shoulder, bounded-well and oblique-well tables use the known global minimum as their reference. Comparing instead to the fitted minimum gives 1,178, 8,423 and 6,558 newly valid ends outside the 3% threshold, respectively. All previously valid sides were numerically unchanged.

- The compact Gaussian upper endpoint is 1.141600690 (exact 1.141598317), with eight measured and reported evaluations. The compact shoulder, bounded wells, and the two versions of the remote-well case stay invalid in single precision. These small examples miss the failures below. [Compact examples](../independent/counterexamples.cxx) · [Remote well](../alternative/remote-well.cxx)
- Shoulder case 87390 gives a valid upper crossing at 0.830712850. The exact endpoint is 1, the analytic endpoint using the fitted minimum is 1.035437457, and double-precision MINOS returns 0.984317254. This objective has a unique conditional minimum. [Shoulder grid](../independent/shoulder-grid.cxx)
- Oblique-well case 90 gives a valid lower crossing at −1.000250917. The exact endpoint is −1.256892358 and baseline double returns −1.256892358. The local finite differences missed the lower nuisance basin. Compact stiff wells also illustrate why double precision alone is an insufficient oracle. Baseline double returns 1 for an exact endpoint of 2.683281573. [Oblique-well grid](../oblique-wells.cxx) · [Remote well](../alternative/remote-well.cxx)
- The correlated grid gains 54 complete contours, four with at least one vertex farther than 3% of `Up` from target. In case 6202 the target relative to the global minimum is 1.00011366 `Up`, and the conditional level of the point `(-0.839977643, 0.959668967)` is 4.88876239 `Up`. Every previously complete contour stays complete. The maximum level discrepancy changes in eight previously complete contours, four for the worse. None of those four crosses the 3% criterion. [Correlated grid](../independent/correlated-grid.cxx)
- In the compact Gaussian budget sweep, the trial accepts 1,143 of 1,200 sides. Twenty-four rejected cases exceed the maximum in both builds. Every accepted case is within budget and the reported evaluations match the actual counts in all 1,200 cases. The correlated budget grid shows the inherited soft-limit issue. Case 4563 gives each side a maximum of 40. Baseline runs 123 total evaluations, with only the upper side valid. The trial uses 201 evaluations, marks both sides valid and sets neither call-limit flag. The stencil reserves space for its own evaluations, but subsequent minimizations in a crossing still receive the original limit. [Gaussian budget probe](../call-budget.cxx) · [Correlated grid](../independent/correlated-grid.cxx)

## Independent replay

A fresh macOS build reproduced the counts above. On Linux x86-64 with GCC 16.2, the same trial preserves 2,165 valid sides and 206 complete contours and adds 501 sides and 194 contours for 44,375 extra calls. All 600 default-precision records match. Gaussian recovers all intervals and contours. The Poisson sample goes from 95 to 101 complete intervals on seeds 0–99 and 94 to 97 on seeds 100–199, with 400 possible in each group and zero complete contours. The Linux probe finds 1,560 wrong new ends with a good double reference in the shoulder grid, 86 in bounded wells and 57 in oblique wells. It also finds six newly complete contours outside tolerance among 50 gained on the correlated grid. Both platforms reject this stopping rule on accuracy grounds.

## Reproduce

Use the baseline standalone archive from ROOT `5a24534344`. Run from the notes checkout with `ROOT_SRC` and `MINUIT_BUILD` pointing to that source tree and build. `S` is a scratch directory. The script links two replacement objects with the unmodified library and runs the existing C++ probes.

```sh
p=$PWD/patches/root/profile-precision/continuation
bash "$p/probes.sh" "$ROOT_SRC" "$MINUIT_BUILD" "$S/probes"
b=$S/probes/base
n=$S/probes/stencil
"$n/shoulder-grid" 1 87390
"$b/shoulder-grid" 0 87390
"$n/oblique-wells" 1 91 949 90
"$b/oblique-wells" 0 91 949 90
"$n/correlated-grid" 1 6203 6202
"$b/correlated-grid" 0 6203 6202
"$b/correlated-grid" 1 4564 4563 40
"$n/correlated-grid" 1 4564 4563 40
```

For the likelihoods, `ROOT_REPO` and `IMINUIT_REPO` point to local source repositories. The parent build script pins both revisions. Pass both variant names to build independent packages.

```sh
q=$PWD/patches/root/profile-precision
d=$S/likelihoods
JOBS=2 bash "$q/build.sh" "$ROOT_REPO" "$IMINUIT_REPO" "$d" base stencil
py=$d/env/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
for variant in base stencil; do
    for first in 0 100; do
        PYTHONPATH="$d/$variant" "$py" "$q/likelihoods.py" --first "$first"
    done
done
"$py" "$q/traces.py" "$d" stencil --precision float --count 200
"$py" "$q/traces.py" "$d" stencil --precision double --count 200
```

For the gradient-only comparison, replace `residual += std::abs(gradient) + uncertainty;` with `residual += std::abs(gradient);` in the patched source, rebuild the binding, and run `likelihoods.py --models poisson` for seeds 0–99. The gradient-only variant ran on macOS only. The rejected stencil was not tested with RooFit.
