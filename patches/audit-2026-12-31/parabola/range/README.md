# MINOS affine crossings with a bounded parameter

The [probe](profile.cxx) runs public MIGRAD and MINOS, using analytic derivatives unless specified. Its Huber loss is `4*x*x` for `abs(x) <= 1/4` and `2*abs(x) - 1/4` outside. The optional nuisance adds `(y - x/8)^2`, so minimizing over `y` leaves the same profile. At `Up = 1` the exact interval is `[-0.625, 0.625]` clipped to the bounds. One case adds `x/4` with `0 <= x <= 1`. Its constrained minimum is at zero and the exact interval is `[0, 5/9]`.

## Bounds

These are the standalone results for ROOT `5a24534344` and the bracketed affine return on Apple clang 21, ARM64.

| Bounds on x | Baseline | Bracketed affine return |
| --- | --- | --- |
| Upper bound 0.65 | Both sides invalid | Both crossings within one ulp of ±0.625 |
| [−0.75, 0.6] | Lower invalid, upper reports its limit | Lower within one ulp of −0.625, upper reports its limit |
| [−0.75, 0.626] | Both sides invalid | Both crossings within one ulp of ±0.625 |
| [−0.625, 0.625] | Both sides invalid | Both sides invalid |
| [0, 1], with tilt and nuisance | Lower reports its limit, upper 0.55555628 | Lower reports its limit, upper 0.55555628 |

With upper bound 0.626, the affine search samples the exact crossing at 0.625. The full outward verification step would reach approximately 0.63125. The patch uses 90% of the available distance if it is shorter than the desired step. The upper endpoint then passes the bracket check. A root exactly at the physical bound has no outward point to verify.

The grid uses 1,001 equally spaced upper bounds from 0.6 to 0.7, three lower limits (unbounded, −0.75 and the negative upper bound), and both nuisance settings. All 6,006 parent fits are valid. A side passes if it is valid, in range up to `1e-14` of roundoff, and within 0.005 of the analytic endpoint. This position tolerance corresponds to 1% in objective level on the Huber tail.

| Baseline → bracketed affine return | Sides |
| --- | ---: |
| Correct → correct | 8,455 |
| Invalid → correct | 3,223 |
| Invalid → invalid | 308 |
| Outside bounds → outside bounds | 26 |

The 26 out-of-range endpoints occur in both builds. Neither build sends a finite out-of-range value to the FCN in this grid.

Without shortening the outward step, the same grid recovers 3,073 correct sides on macOS. The shorter step adds 150. On Linux x86-64 the final version retains 7,432 correct sides, gains 3,990, leaves 558 invalid and inherits 32 outside the bounds.

## Call limits

On the symmetric box `[-1, 1]`, counts below are per MINOS side and exclude the parent fit. Passing `maxcalls = 0` selects the library default.

| Profile | Bracketed affine return |
| --- | --- |
| No nuisance | Budgets 1–3 return a call limit after 3 calls. Budget 4 returns a call limit after 4 calls. Budget 5 returns the exact crossing after 5 calls. |
| Quadratic nuisance | Budgets 3–6 return a call limit after 6 calls. Budgets 8–10 consume their full allowances and return a call limit. Budget 11 returns the exact crossing after 10 calls. |

The initial three profile fits each receive the original budget. They can exhaust the cumulative allowance before the first verification fit. With one nuisance and budget 10, the last verification fit flags a call limit when it consumes its last permitted call. The same fit converges with budget 11 and performs the same number of FCN evaluations. For the default budget with nuisance, baseline evaluates 18 times per side and reports 7, including a failed profile fit after a nonfinite trial coordinate. The candidate reports all 10 actual calls for the recovered crossing.

With numerical derivatives, one nuisance and `x <= 0.6002`, the three lower-side samples take 24 calls. Each verification takes eight calls to finish, with five calls before the seed's budget check. A budget of 25 hits the call limit at 29 calls during the first verification. A budget of 33 hits it at 37 during the second. A budget of 40 also flags the limit after 40 calls. Budget 41 returns the crossing after 40 calls. All candidate counts in this case match the FCN counter.

## Replay

Run from the repository root against the prepared `bin/base` and `bin/bracket-limit-hit` standalone archives. [Baseline build instructions](../../../root/validation-1231/README.md)

```sh
bash patches/audit-2026-12-31/parabola/range/run.sh
```

The optional arguments set the builds directory, scratch directory and candidate archive name. The runner defaults to `tasks/night-1231` for the builds and `tasks/range-1231` for results, both under `MINUIT_CHECKS_DATA` or `$HOME/data/minuit-checks`. The TSV output includes reported and observed FCN counts and tracks nonfinite and out-of-bounds input coordinates separately.
