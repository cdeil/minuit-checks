# When does Minuit.scipy need scaling?

**Two iminuit changes for review.** Preserve tiny intervals before calling SciPy. After the call, initialize HESSE from the parameter steps. Even with both changes, the pinned ROOT C++ code can move a good SciPy result when converting it back. The conversion fix in [ROOT #24707](../../root/two-sided/) matters here.

| Stage | Reproducer | Proposed change |
|---|---|---|
| Before SciPy | The [wrapper](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/iminuit/minuit.py#L1287-L1317) tightens [0, 4 × 10⁻¹²] to a lower bound of 5.96 × 10⁻⁸, above the upper bound. [10⁸, 10⁸ + 4] also fails. | [bounds.patch](bounds.patch) caps the margin by the interval and step. Keep a representable interior value. Check the actual one-sided transform for a rounded zero. |
| Back to ROOT | With limits [0, 10⁹] and strategy 0, SciPy finds 1.5. iminuit reports a valid fit at 953.674 with cost 0. The cost there is 90,663,535. | The transformation file in [#24707](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/MnParameterTransformation.cxx) recovers 1.500000000002. No Python formula needed. |
| HESSE | At an exact optimum L-BFGS-B can return an identity inverse Hessian. [The binding](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/functionminimum_extra.cpp#L51-L85) uses its diagonal to set difference steps. In [10⁻¹², 5 × 10⁻¹²] a step of 1 spans the box many times. | [hesse-step.patch](hesse-step.patch) reuses Minuit2’s initial gradient calculator for curvature and probe sizes. Preserve SciPy’s gradient and inverse Hessian for EDM. |

See also [uncounted evaluations beyond the limits](probes.md), an independent proposal for derivative-free methods.

## Independent test correction

[gradient.patch](gradient.patch) fixes the b derivative in the [SciPy test helper](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/tests/test_scipy.py#L10-L19). For (b − 1)²/4 the derivative is (b − 1)/2. At b = 2 a central difference gives 0.5. The helper supplied 1 while the Hessian already used the correct 0.5. All 114 SciPy tests passed on macOS and Linux with the corrected derivative. No library change.

## Reproduce the first failure

```python
from iminuit import Minuit

m = Minuit(lambda x: ((x - 1.5e-12) / 1e-13)**2, 1.5e-12,
           grad=lambda x: [2 * (x - 1.5e-12) / 1e-26])
m.limits[0], m.errors[0] = (0, 4e-12), 1e-13
m.scipy()
```

With the bounds change alone SciPy accepts this case. Subsequent HESSE can still invalidate it. With both changes the fit and the covariance are valid. [The original inclusion of SciPy](https://github.com/scikit-hep/iminuit/pull/659) already had the fixed inward shift at zero.

## What happens when the solver has to move?

The [grid](grid.py) uses a known quadratic optimum and analytic gradient. Start once at the solution to isolate the handoff, then at 0.3 to exercise the search. Each column has 1,008 trials. All counts below are passes. Where they differ, macOS arm64 is first, Linux x86_64 second.

| Variant | At solution | Search |
|---|---:|---:|
| iminuit develop e030ff1 | 384 | 216 |
| Stock, scaled by the supplied step | 672 | 672 |
| Bounds change alone | 606 / 618 | 288 / 312 |
| HESSE change alone | 402 | 216 |
| Both iminuit changes | 766 / 798 | 284 / 312 |
| + ROOT conversion file | 990 | 366 |
| + [small positive scalar fix](../../root/scaling/scalar.patch) | 1,008 | 366 |
| All four with power-of-ten scaling | 1,008 | 840 |
| All four with starting-step scaling | **1,008** | **1,008** |

The two iminuit patches eliminate 240 rejected intervals in each column. **Hold the bounds change for integration testing with ROOT.** On macOS, with the old ROOT code, the two Python-package changes also increase search misses flagged valid from 156 to 190. The extra accepted inputs can expose failures downstream. The grid lost no previous passes. Most rows are repeated changes of units for the same simple model. Passing here gives no guarantee on other models.

### Why scaling still helps

For [0, 4] with an optimum of 1.5 and σ = 0.1, direct SciPy L-BFGS-B stops at 0.3 after one call if all inputs are multiplied by 10⁻¹² or by 10¹². Both runs satisfy its [projected-gradient stopping rule](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-lbfgsb.html). In tiny units the remaining distance to a bound is tiny. In large units the derivative is tiny.

In a narrow interval around 10⁸, dividing by a power of ten from the starting value makes the entire box tiny. All 168 search misses in the power-of-ten row are this shifted case. Scaling by a meaningful starting step avoids that here. These are equivalent synthetic fits rewritten in the chosen units. They exercise the scaling policies independently of Gammapy. The [actual Gammapy adapter](../../../checks/scaling/) has separate responsibilities for units, steps and nonlinear transformations.

**Recommendation.** Keep model units in Gammapy. Try explicit step scaling for selected iminuit examples. Test constraints, gradients, Hessians, covariance, profiles, bad step estimates and zero starts before adding an automatic convention. In [a separate MIGRAD comparison](../../root/scaling/) step scaling lost two prior passes.

## Reproduce

```sh
patches/iminuit/scipy/run.sh
```

Requires Bash, uv, Git, curl, CMake and a C++17 compiler. The [runner](run.sh) downloads public sources to temporary storage. An optional output directory keeps the scored rows. It builds [iminuit e030ff1](https://github.com/scikit-hep/iminuit/tree/e030ff15a06f50a7f15a3da3422aaa91869c427e) and its pinned [ROOT C++ copy](https://github.com/GooFit/Minuit2/tree/035820a70b41c3e29dafa1ea564b884b56ef0599). For the integration experiment it substitutes only the conversion file at 69784e8 and then applies the scalar change. It runs the SciPy tests with the original C++ dependency and both iminuit patches.

- Seven units, six bound configurations, two optima, three initial steps, one or two free parameters. SciPy chooses L-BFGS-B with bounds and BFGS without them. The second parameter starts at its optimum of zero.
- Score the returned parameters. Require valid status, x within 0.001 in common units and |y| < 0.01. Strategy 0 isolates the SciPy point. Strategy 1 additionally requires accurate covariance status and σ within 2%. The precise rules are in [grid.py](grid.py) and [score.awk](score.awk).
- On macOS the eight new tests failed on the parent. Both machines passed all 122 SciPy tests with the two changes. Full suite, Python 3.14 and SciPy 1.18.0, with 912 passed and 14 skipped on macOS and 913 passed and 13 skipped on Linux. No full ROOT or RooFit build.
