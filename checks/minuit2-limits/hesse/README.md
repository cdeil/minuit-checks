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
