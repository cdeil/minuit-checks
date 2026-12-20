# Does an accurate covariance require measurements on both sides?

**For discussion.** [The proposed diagnostic](resolution.patch) leaves the fit and uncertainty values alone. It questions the accuracy flag when both HESSE samples land on the same side of the parameter. All 15 GoogleTests and 14 CTests passed on macOS and Linux. Eight existing iminuit assertions disagree with this meaning of “accurate”.

## The distinction

For F = (x − 1.5)² inside [0, 10¹⁴], the answer is 1.5 ± 1. The interval fits easily inside the limits. HESSE evaluates the cost at 1.5, 6.35 and 24.70. It reports 0.54737, with an accurate covariance and no parameter at a limit. The calculation in the angle can finish normally while missing the physical curvature.

| After explicit HESSE on the ROOT draft | x | σ from covariance | Valid | Positive definite | Accurate | At limit | Calls |
|---|---:|---:|---|---|---|---|---:|
| Original | 1.5 | 0.54737 | yes | yes | yes | no | 10 |
| With diagnostic | 1.5 | 0.54737 | yes | yes | **no** | no | 10 |
| Control [0, 10⁹], either | 1.5 | 0.99999 | yes | yes | yes | no | 10 |

The test checks the final diagonal probes in x, in either order. The centre has to be strictly between the two probes. No additional objective calls or absolute tolerance. The candidate appends one Minuit2 error status, retaining positive definiteness and the same covariance update measure. This preserves MIGRAD's use of the matrix. The existing external status changes from 3 to 1. The [spacing experiment](README.md) instead tries to improve σ itself and changes the path of a fit.

## What it catches

| Test | Incorrect σ labelled accurate before | After | Correct σ losing its label |
|---|---:|---:|---:|
| 2,268 direct HESSE calls, Mac and Linux | 1,467 | 549 | 0 of 720 |
| Full MIGRAD, interior subset, Mac | 55 | 15 | 0 of 270 |
| Same, Linux | 60 | 20 | 0 of 270 |

[Reproduce](run.sh) with `patches/root/hesse/run.sh "$HOME/code/oss/root"`. [The comparison](resolution.awk) requires every other printed field to agree, including counts, on both grids. Direct HESSE uses a 1% σ tolerance. The second grid contains 1,920 fits. The σ comparison uses only valid fits targeting 1.5 with excess cost ≤ 0.01 and allows 5%. The status changed on 762 of the 1,920 fits including genuine boundary solutions. That wider change deserves review. Bracketing cannot detect large unequal spacings, coarse costs or all errors in mixed derivatives.

## What it would mean for iminuit

[The existing test](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/tests/test_scipy.py#L107-L141) expects an accurate covariance with strategy 1 even when a limit is active. For example, minimize a² + (b − 1)²/4 + 3 with a ≥ 0. On macOS, `m.scipy()` gives a ≈ 6 × 10⁻⁸, a reported error of 0.418 and √Cₐₐ ≈ 0.000347. The unconstrained scale is 1. An active constraint changes the interpretation of the interval.

- **Existing convention.** The flag describes which matrix MINUIT supplied. The separate [at-limit flag](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/iminuit/util.py#L477-L486) warns for this example. It misses the wide interval above.
- **Possible new convention.** Require evidence of physical curvature too. The [downstream test proposal](iminuit-status.patch) checks that the fit stays valid and positive definite, and expects the accuracy flag to be false for the four active-bound configurations, with and without gradients.
- **Recommendation.** Agree on the semantics first. If existing users rely on the current flag, expose the diagnostic separately. Check old readers of serialized results before adding a new enum value. Same-build iminuit pickle round trips retained both flags.

### Downstream replay

In a temporary archive of [iminuit e030ff1](https://github.com/scikit-hep/iminuit/tree/e030ff15a06f50a7f15a3da3422aaa91869c427e) with [its pinned dependency](https://github.com/GooFit/Minuit2/tree/035820a70b41c3e29dafa1ea564b884b56ef0599) under `extern/Minuit2`, replace these files with their versions from [ROOT 69784e8](https://github.com/root-project/root/tree/69784e8243adead44187addc5d2a9c233203d022/math/minuit2). Use `root` and `checks` as absolute checkout paths.

```sh
for path in src/{MnParameterTransformation,ModularFunctionMinimizer,FumiliMinimizer}.cxx inc/Minuit2/ModularFunctionMinimizer.h; do
    git -C "$root" show "69784e8243adead44187addc5d2a9c233203d022:math/minuit2/$path" > "extern/Minuit2/$path"
done
git apply -p3 --exclude='extern/Minuit2/test/*' --directory=extern/Minuit2 "$checks/patches/root/hesse/resolution.patch"
git apply "$checks/patches/root/hesse/iminuit-status.patch"
```

Rebuild the extension after changing C++. Run `python -m pytest -o addopts="" -q` with the rebuilt package on the import path. The original C++ and tests passed 904 on Mac (14 skipped) and 905 on Linux (13 skipped). Changing either side alone failed the same eight assertions. With both patches the full counts returned to 904 and 905. The [test function's gradient correction](../../iminuit/scipy/gradient.patch) is independent.
