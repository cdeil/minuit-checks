# Rounded MINOS profile levels

The linear-profile return in `c7fc99cf51` accepts a sampled point when the interpolant is affine and rising, the reported FCN value equals `aim`, and `precision * abs(aim) < 0.01 * Up`. These one-parameter examples use `Up = 1` and an analytic minimum at zero. Each analytic interval is for the objective before rounding. All parent fits were valid.

## Convex Huber profile

Set `h = 9/64`. The unrounded profile is `H(x) = x²` for `abs(x) <= h` and `H(x) = 2*h*abs(x) - h²` beyond that point. The Hessian error is 1, and the analytic endpoints are ±`4177/1152` (approximately ±3.625868). The fit uses the analytic derivatives of H, and scalar FCN evaluations use the rounding specified in the table.

At offset `2^50`, binary64 spacing is 1/4. The offsets and rounding modes that produce the bad return give increases `0.25, 0.5, 0.75, 1` at the sampled positions `abs(x) = 1, 2, 3, 4`. MINOS reports ±4 with an FCN increase of exactly 1. The underlying level is `H(4) = 4527/4096 = 1.105224609375`. This is a 10.52% level error and a 10.32% endpoint error.

The last column uses the alternative guard `max(precision, double_epsilon) * max(abs(aim), abs(fmin), Up) < 0.01 * Up`. The table gives the status of both sides. `Q(H)` denotes H rounded to the nearest quarter.

| Evaluated FCN | Declared precision | Baseline | Linear-profile return | Alternative guard |
| --- | --- | --- | --- | --- |
| Binary64 `2^50 + H` | Default | Invalid | Invalid | Invalid |
| Binary64 `2^50 + H` | `2^-60` | Invalid | ±4 | Invalid |
| Binary32 `2^21 + H` | Default | Invalid | ±4 | ±4 |
| Binary32 `2^21 + H` | Binary32 epsilon | Invalid | Invalid | Invalid |
| `Q(H)` | `1/8` | Invalid | Invalid | Invalid |
| `Q(H) - 1` | `1/8` | Invalid | ±4 | Invalid |

Subtracting 1 from `Q(H)` preserves every represented objective increment and moves `aim` to zero, so the original precision product is zero. The alternative guard uses `Up` and the magnitude of the minimum as additional scales. The binary32 case shows that a bound computed with the default binary64 precision can still miss FCN rounding that is larger than declared.

## Smooth shallow profile

This even profile is twice continuously differentiable and strictly increases with `abs(x)`. The polynomial core has curvature 8 at zero. The next segment equals `abs(x) - 0.25` up to `abs(x) = 1`. A quintic smoothly joins that segment to the outer branch `1 + 2^-14 * (abs(x) - 1.75)` at `abs(x) = 1.25`. The value there is `1 - 2^-15`, and the unique crossing on each side is at ±1.75. [Profile and derivatives](profile.cxx)

With binary64 offset `2^39`, the sample at `abs(x) = 1.25` rounds to the same reported value as the target because `2^-15` is one-quarter of a unit in the last place there. The points at `abs(x) = 0.5, 1, 1.25` have reported increments `0.25, 0.75, 1`. Both guards pass at the default precision. The baseline reports both sides invalid. Both variants report ±1.25. The relative endpoint error is 28.57% and the objective increment error is about 0.0031%, within the 1% level tolerance. Without the offset, all three binaries return approximately ±1.25003052 via the existing convergence criterion on the same shallow profile. Resolving the target value by the amplitude check gives limited information about its location when the local slope is this small.

Across these replay cases, the patch retains every baseline-valid endpoint. The only baseline-valid endpoints are those of the centered shallow profile, whose positions already miss the analytic targets.

## Bracket check

[Checking both sides](../bracket-limit-hit.patch) rejects the shifted Huber and shallow examples on both macOS arm64 and Linux x86-64. The original, centered shallow example is still accepted in both builds at ±1.250031 instead of ±1.75. Its apparent agreement in function value illustrates why the coordinate check is needed.

## Replay

Build the standalone Minuit2 baseline and run the following command from the repository root. The optional first argument points to a different baseline directory. [Baseline build instructions](../../../root/validation-1231/README.md)

```sh
bash patches/audit-2026-12-31/parabola/precision/run.sh
```

The runner compiles the baseline crossing, the intermediate exact return, the alternative guard and the bracket check with the same flags against the same archives. It prints each side's validity and endpoint, the analytic upper endpoint, the underlying objective level and the observed FCN increment at the reported upper endpoint. The results above use ROOT `5a24534344` and Apple clang 21 on ARM64. Set `MINUIT2_SOURCE` and `MINUIT2_BUILD` to use an alternate source tree and standalone build at the pinned revision. Generated files go under `MINUIT_CHECKS_DATA`, which defaults to `$HOME/data/minuit-checks`, or into the second positional argument.
