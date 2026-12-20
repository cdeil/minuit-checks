# Does HESSE measure the curvature at the requested point?

Start at the exact minimum of `F(x) = (x − 1.5)²`, with limits `[0, b]`, a step
of 0.1 and `Up = 1`. The external curvature is 2. A change of 1 in either
direction raises the cost by 1, so the expected error is 1.

[The example](hesse.cpp) calls numerical HESSE directly, with no preceding fit.
It records every external x passed to the objective, the reported parameter
error and the state's `IsValid()` flag. The flag cannot establish that the
reported error is accurate. The separate `migradFirst` field comes from a
fresh MIGRAD fit with an analytic gradient on the unmodified library.
The [narrow patch](../narrow.diff) tests only the conversion formulas.

At b = 10¹⁴ the narrow patch restores the centre to about 1.5. The
[minimum angular step](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnHesse.cxx#L220-L238)
is larger than the distance to the turning point. One probe crosses the turn,
so both probes land above the centre, at about 24.7 and 6.35. This explains
why fixing the centre alone still leaves an inaccurate curvature estimate.

## Reproduce

Use a [public ROOT clone](https://github.com/root-project/root) containing [the baseline commit](https://github.com/root-project/root/commit/13fa4754e611b6dafe036acd253b5e841ea5b4d2),
Bash, CMake, a C++17 compiler, patch and Python 3.10 or later. Run from
the minuit-checks root. Replace the example path with your local clone.
Any checked-out branch works because the script uses `git archive` at the pinned commit.

```sh
checks/minuit2-limits/hesse/run.sh /path/to/root > hesse.json && mv hesse.json docs/limits/hesse.json
```

The script extracts the required source files into a temporary directory
under `$MINUIT_CHECKS_DATA/tasks` (default `~/data/minuit-checks/tasks`).
It builds standalone Minuit2 twice and leaves the ROOT checkout untouched.
The [recorded results](../../../docs/limits/hesse.json) include the compiler
and platform. Rounding and the sequence of evaluations may vary across builds.

## Optional diagnostic for this parabola only

```sh
checks/minuit2-limits/hesse/run.sh /path/to/root --diagnostic
```

This experiment runs only in the temporary build. Neither change is deployed
on the site or included in the conversion patch. The command prints HESSE
errors for three successive builds.

1. Apply the narrow conversion patch.
2. [Lower the step floor](floor.diff) to the smaller of the usual floor
   and 1% of the angular distance to the nearest turn, `π/2 − |u|`.
   Only apply the cap for a positive distance.
3. [Also cap the initial step](step.diff) inherited from the gradient calculation.

| Upper limit | Narrow | Lower floor | Also cap initial step |
|---:|---:|---:|---:|
| 10⁶ | 0.99999988 | 0.99999988 | 0.99999988 |
| 10⁸ | 0.99999897 | 0.99999897 | 0.99999897 |
| 10⁹ | 0.99998831 | 0.99998831 | 0.99998831 |
| 10¹² | 0.98851308 | 0.98851308 | 0.99998750 |
| 10¹⁴ | 0.54737306 | 0.54737307 | 0.99998751 |
| 10¹⁶ | 0.06526627 | 0.06526627 | 0.99998760 |

Reducing the floor alone leaves the inherited step too large. At 10¹⁴,
capping that step brings the diagonal probes to 1.53015 and 1.47015.
Earlier gradient evaluations still cross the turn. This test assumes one
two-sided parameter on the principal branch, a smooth noiseless objective
and a known interior minimum. Smaller steps can amplify noise or round
to identical points. The 1% choice illustrates the effect and has no
general optimality guarantee.

## Does the smaller step generalize?

```sh
checks/minuit2-limits/hesse/run.sh /path/to/root --stress > docs/limits/stress.tsv
```

[stress.cpp](stress.cpp) calls HESSE at the known minimum. Compare the narrow conversion alone with that conversion plus the two step changes. Only the two-sided transform on its principal branch gets the experimental cap. It affects the first trial and lower floor. HESSE can still adapt later steps. No solver in the browser has these changes. The [50 recorded cases](../../../docs/limits/stress.tsv) use the same ROOT pin, macOS arm64 and Apple Clang 21 as the original test. A zero in the upper column denotes an unbounded control.

Set d = x − 1.5. With Up = 1 the smooth reference profile d² has uncertainty 1.

| Case | Cost or setting | Why |
|---|---|---|
| smooth | d² | Check the original one-dimensional example. |
| correlated | d² + (y − 2d)² | Minimizing over y leaves d². Recovering it from local curvature needs the mixed x,y derivative. |
| central | Same cost with [central differences for mixed derivatives](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnHesse.cxx#L348-L370) | Change only this option on the default strategy. Four evaluations replace one for the mixed term. |
| offset | 10⁶ + d² | A constant leaves the exact curvature unchanged. Minuit2 uses the absolute cost to choose step sizes. |
| rounded | d² rounded to 0.001 | A deterministic test for limited cost precision. Local curvature of the staircase is undefined at jumps and zero on plateaus. Compare with the smooth underlying scale only. |

At b = 10¹⁴ the smaller step changes the correlated result from 3.66048 to 1.02061. With the step change and symmetric mixed derivatives it is 0.99994, at 22 calls versus 19. Changing only the mixed derivative gives 0.28074. In the rounded example the small-step result is 0.94868. All cases report a valid state and a covariance. These flags describe the numerical result, and cannot establish the uncertainty is close to the expected scale.

A useful next test would compare more than one step size, check that model values actually straddle the centre, and require the cost change to rise above the model's evaluation noise. If no such step exists, report that limitation. A fixed percentage alone is insufficient.
