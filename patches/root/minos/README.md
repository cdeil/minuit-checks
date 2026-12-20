# MINOS at a limit and in small units

Two independent decisions in ROOT C++ can spoil an interval **after a correct fit**. Apply [exact-limit.patch](exact-limit.patch) first, then [direction.patch](direction.patch) which reuses the same test includes. Both target [ROOT 13fa475](https://github.com/root-project/root/tree/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2). Neither requires a new setting.

## 1 · When the best fit equals the bound

Minimize x² + y² with x ≥ 1. The minimum is (1, 0). The set with cost up to one above the minimum projects onto **[1, √2]**.

[MnMinos](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnMinos.cxx#L117-L138) shortens the outward step to zero. [MnFunctionCross](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnFunctionCross.cxx#L67-L101) uses its sign to decide which limit to check. A zero step has lost that information. The scan repeats evaluations at a fixed point. [MinosError](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/inc/Minuit2/MinosError.h#L49-L85) correctly flags the failed side as invalid, then supplies a Hessian fallback that can extend outside the allowed domain.

**Proposed change.** Before changing any other parameter, return the existing “at limit” result for an outward scan from exactly that bound. The distance is zero and this side needs no evaluations. Keep the inward scan. No numerical threshold. The regression checks both signs, the flags, the fixed parameter state, the actual call count and the opposite endpoint. This convention describes a truncated interval. It makes no claim about frequentist coverage at a boundary.

## 2 · An interior fit in small units

Change only the unit s. The fit, covariance error and interval in x/s should stay the same.

```python
from iminuit import Minuit

for s in (1.0, 1e-16):
    m = Minuit(lambda x, y: ((x / s - 1.5) / 0.1) ** 2 + y**2, x=1.5 * s, y=0)
    m.errors = (0.1 * s, 0.1)
    m.limits["x"] = (0, 4 * s)
    m.migrad().minos("x")
    e = m.merrors["x"]
    print(e.is_valid, [(m.values["x"] + d) / s for d in (e.lower, e.upper)], e.nfcn)
```

| s | Before | Calls | After | Calls |
|---:|---|---:|---|---:|
| 1 | [1.4, 1.6] | 10 | [1.4, 1.6] | 10 |
| 10⁻¹⁶ | **[0, 4] valid** | 0 | [1.4, 1.6] | 10 |

Here the step is nonzero. The [same loop](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnFunctionCross.cxx#L67-L101) compares two physical distances directly with a dimensionless precision. Both look small. The code immediately reports "at limit" even though many steps fit on each side.

**Proposed change.** Count the steps to the limit. Skip directions with no bound ahead and limits beyond the existing 100-step search range. Pass the resulting dimensionless distance through the ordinary profile check. A short physical step can still have a large cost. One test deliberately cuts off the upper side at 1.55 to verify real truncation.

[The grid](units.py) starts at the known minimum of R(z)² + (y − a z)² with z = x/s. R is linear or a scaled exponential. Its inverse gives both crossings exactly. Each unit has 36 boxes, 3 profile shapes and 2 nuisance slopes. A pass requires valid status and both endpoints within 0.01 in z, including physical truncation.

| s | Correct before / 216 | With direction change |
|---:|---:|---:|
| 1 | 216 | 216 |
| 10⁻¹² | 216 | 216 |
| 10⁻¹⁵ | 190 | 216 |
| 10⁻¹⁶ | 78 | 216 |
| 10⁻¹⁸ | 40 | 216 |
| 10⁻²⁴ | 40 | 216 |

On both macOS arm64 and Linux x86-64 all 516 incorrect intervals were marked valid. The grid isolates the direction change with the exact-limit patch applied to both builds. The direction change also affects the shared two-coordinate contour search. These tests focus on MINOS.

## A source with uncertain background

[The synthetic example](../../../checks/scaling/onoff.py) uses the Gammapy 2.2 adapter, native iminuit MIGRAD and MINOS. The expected counts in the source and control regions are 10x + b and 5b. We observe 3 and 50. The unconstrained estimate is negative, so x ≥ 0 gives **x = 0**. At fixed x the fitted background b solves a quadratic. Solve it independently, find the Δcost = 1 crossing with Brent's method and check the profile against [Gammapy WStat](https://docs.gammapy.org/dev/user-guide/stats/fit_statistics.html).

With flux unit 10⁻¹², initial value zero and scale equal to the initial step of 0.1, the reference interval is **[0, 0.074271]**. On macOS, the original MINOS returns an invalid lower endpoint of −0.058565 and the correct upper endpoint in 212 calls. The exact-limit change gives the reference interval in 24 calls.

Six source counts × three upper limits × three units × five starts × three step sizes give **810 fits per scale choice**. The background keeps its original units. The table counts valid intervals with both endpoints within 1% of the reference width. We only run MINOS for a valid minimum with excess cost ≤ 0.01. The arrows isolate the exact-limit change on the same engine.

| Flux scale | macOS minima | macOS intervals | Linux minima | Linux intervals |
|---|---:|---:|---:|---:|
| 1 | 753 | 666 → 734 | 783 | 743 → 768 |
| Gammapy scale10 | 792 | 721 → 780 | 798 | 771 → 786 |
| Starting step | 810 | 747 → 810 | 810 | 792 → 810 |

No passing interval was lost. Adding the direction change preserved these pass counts. It can cost more calls, for example 32,928 → 33,318 in the unscaled macOS grid. The grid repeats the same physical cases across different units. Its success rate depends on that design. The large platform difference is a reason to compare the same input on the same build. Substituting only [the conversion source from #24707](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/MnParameterTransformation.cxx) still leaves 18 step-scaled interval failures on each machine. The exact-limit change resolves all 18. That file also includes the earlier one-sided work. This substitution does not include the full PR's changes to starting rules.

## Reproduce

From minuit-checks, with a ROOT clone containing the revision above, run

```sh
patches/root/test.sh /path/to/root patches/root/minos/{exact-limit,direction}.patch
patches/root/minos/run.sh
```

The second command takes an optional output directory for raw rows. It downloads [iminuit e030ff1](https://github.com/scikit-hep/iminuit/tree/e030ff15a06f50a7f15a3da3422aaa91869c427e) and its [pinned ROOT snapshot](https://github.com/GooFit/Minuit2/tree/035820a70b41c3e29dafa1ea564b884b56ef0599), builds five wheels with uv, then compares them under Python 3.14. Labels are base, minos (exact limit), cross (both patches), conversion (conversion file only) and both (conversion plus exact limit). The stock Python source prints a release version during the build. The commits identify the actual inputs.

- Both patches passed 13 GoogleTests, 14 standalone CTests and four covariance cases on macOS arm64 (Clang 21, Release) and Linux x86-64 (GCC 16.2, Debug). The two new tests also passed with ROOT #24707.
- With both changes in the pinned iminuit engine on macOS, 904 tests passed and 14 skipped. Full ROOT, RooFit and Intel macOS remain untested.

Rebuild the [photon example](https://christophdeil.com/minuit-checks/scaling/photons.html) from saved rows on macOS with `node patches/root/minos/record.mjs /path/to/rows > docs/scaling/photons.json`. The selection fixes the flux unit at 10⁻¹², the start at zero and the physical step at 0.1. The curve is computed in the browser. The fitted values, intervals and counts are recorded.
