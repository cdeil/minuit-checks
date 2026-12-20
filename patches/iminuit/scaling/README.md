# Should iminuit choose a parameter scale?

**Document an explicit choice first.** [FAQ patch](units.patch) for [iminuit e030ff1](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/doc/faq.rst). Its example starts a nonnegative flux at zero. It gives 1.500011 × 10⁻¹² and variance 9.999991 × 10⁻²⁷ on both 2.33.0 and e030ff1 on macOS. [Documentation check](../docs/).

If one fit parameter is a small departure from a large reference, model **the departure itself** when possible. A wrapper can rescale the step and offset. If it has to add the reference back before every call, precision can still be lost inside the model.

## Test the minimum, covariance and interval together

[Run the experiment](../../../checks/scaling/affine.py) with `uv run --python 3.14 checks/scaling/affine.py`. Each row is 1,440 fits of the same correlated quadratic using the released iminuit 2.33.0. Each cell gives macOS arm64 and Linux x86-64 results, in that order. “Lost” counts previously passing cases that now fail at least one check.

| How we give x to MIGRAD | Minimum | All three | Lost |
|---|---:|---:|---:|
| Physical input X | 1272 / 1360 | 836 / 889 | — |
| Divide by power of ten from start | 1364 / 1374 | 1045 / 1044 | 15 / 28 |
| Divide by starting step | 1392 / 1392 | 1100 / 1097 | 12 / 24 |
| Subtract start | 1294 / 1356 | 831 / 871 | 11 / 23 |
| Subtract start, divide by step | 1390 / 1390 | 1084 / 1084 | 22 / 32 |
| Same, model directly in local units | 1400 / 1400 | 1160 / 1160 | 0 / 0 |

All 12 and 24 losses for step scaling involved an offset of 10⁸ and missed the covariance check. Even with the correct starting step there were three such losses on macOS and four on Linux. Conversely, step scaling eliminated all 179 and 244 incorrect intervals marked valid. [A ROOT change](../../root/minos/) addresses this directly for small units.

**Example.** Use X = 10⁸ + x, with x ≥ 0. Start at x = 1.5, y = 2.3, with a much too small x step of 10⁻⁷ and numerical derivatives. On macOS step scaling found x = 1.4997 with a correct profile interval. The largest relative error in a covariance entry was 95%, despite an accurate flag. The local model reduced this to about 2 × 10⁻¹⁰. All 240 covariance misses that remained for the local model on either machine had limits [0, 10⁹]. A separate [HESSE problem](../../root/hesse/) remains.

## How to interpret this

Let Δ be the displacement from (1.5, 2). The cost is Δᵀ C⁻¹ Δ with σ = (0.1, 0.2) and correlation −0.8. The profile interval for x is exactly [1.4, 1.6]. Only the first coordinate changes. Write X = unit × (offset + x) and X = origin + scale × z. The wrapper computes x = X / unit − offset. The local model computes x = (origin / unit − offset) + (scale / unit) × z. This reordering needs knowledge of the model.

- Four units × two offsets × four limit choices × three starts × five step sizes × three derivative options. Steps span 10⁻⁷ to 10⁵. Power-of-ten scaling emulates [Gammapy’s linear default](../../../checks/scaling/) on a fresh parameter. Its actual adapter is tested separately.
- The Jacobian J is diagonal with entries scale / unit and 1. Apply Jᵀ to the gradient, Jᵀ H J to an analytic Hessian and J Cᵤ Jᵀ to transform a fitted covariance back. Pass transformed limits and steps. Map both MINOS endpoints back to x.
- Require valid MIGRAD with excess cost ≤ 0.01 at the returned point. After HESSE require accurate status and every covariance entry within 2%. Require valid MINOS with both endpoints within 0.002. These are comparison thresholds for a controlled problem. The grid repeats inputs across units and includes deliberately poor steps.
- Use `--rows` to print the inputs, method, six flags (minimum, covariance, interval, all, incorrect valid interval, incorrect accurate covariance), returned x, excess cost, largest relative covariance error and interval endpoints.
